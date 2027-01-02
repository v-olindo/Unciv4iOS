# Mounted and animal-borne units

Branch `claude/units-mounted`. Everything here is modelled in Blender by the scripts of [tools/models3d/studio](../../../tools/models3d/studio/README.md).

**Done:** the horse; the Horseman of the Mediterranean, of East Asia and of the Near East (two different riders on two different horses each); the Chariot Archer and the War Chariot. **Still from the older generator:** every other mounted unit, see the end.

## The horse

| Part | File | How |
|---|---|---|
| Body | `horse_sculpt.py` | Starts from "1801005 - Ping Pong", a ZBrush sculpt of a real horse by artylobster (CC BY 4.0). Its clay mane, tail and ears are taken off and the skin beneath is closed, ears are modelled anew, the face keeps every detail of the sculpt; a clean quad cage of 26,000 faces is fitted to it |
| Skeleton | `horse_rig.py` | 30 bones: trunk, loins, two for the neck, head, ears, two for the tail; blade, upper arm, forearm, cannon, pastern, hoof; thigh, gaskin, cannon, pastern, hoof. IK for four hooves, with poles for knees and hocks |
| Gaits | `horse_gaits.py`, `gaits.json` | Curves of the limbs measured from three animations by creatureanimator (CC BY 4.0), timing from published measurements (below); a hoof that is down goes back exactly as fast as the ground |
| Peoples' horses | `horse.py`, `BUILDS` | mediterranean 1.40 m, steppe 1.34, nisean 1.50, arabian 1.47, iberian 1.53, destrier 1.52, remount 1.55: lengths of legs and cannons, bone, trunk, croup, neck and head |
| Coats | `horse_coat.py` | bay, dark bay, chestnut, black, grey, white, dun, palomino, old grey (smoke on knees and hocks, stains, brown mane) as data: colours of body, back, belly, points and hair; dun with its stripe and bars, dapples, white legs to a given height, star to blaze |
| Coat as hair | `horse_fur.py` | 45 directions in which hair lies and three whorls, turned evenly over the body; 1.3 million hairs in Cycles with Blender's hair shader. Skin shows at muzzle, eyes, ears, groin; veins on cheek, belly and legs; chestnuts; folds at elbow and stifle; dust and mud; sweat and flattened hair around the tack |
| Long hair | `horse_hair.py` | Mane, forelock, tail, whiskers and lashes: guides fall and lie on the body, 80,000 strands gather into bunches and locks, fray and stray. Long, short or cut mane; loose, plaited or knotted tail; loose, parted or bound forelock |
| Tack | `tack.py`, `saddlery.py` | Cast onto the animal's own surface, so it fits every build. Straps have thickness, dressed edges, a creased line and stitches; buckles with tongue, keeper and holes, toggles; rivets, discs, cloth with weave, hem and fringe |
| Riders | `rider.py`, `mounted.py` | Seated by contact: pelvis down onto the back, thighs closed until they touch, then the calves. Clothes fall over man, saddle and horse. 44 bones for both |

### Gaits against measurements

| | Walk | Trot | Canter | Gallop |
|---|---|---|---|---|
| Stride, here | 1.08 s, 1.72 m | 0.72 s, 2.45 m | 0.60 s, 3.10 m | 0.46 s, 4.60 m |
| Measured | 1.1 to 1.3 s, 1.57 to 1.93 m | 0.63 to 0.78 s, 2.50 to 3.55 m | 0.59 s, 2.6 m | 0.50 s, 6.0 m at 12 m/s |
| Hooves land at, here | 0, .25, .50, .75 | 0, .50 | 0, .25 and .27, .48 | 0, .12, .33, .50 |
| Measured | 0, .25, .50, .75 | 0, .50 | 0, .22 to .26, .47 | 0, .13, .27, .47 |
| Time on the ground, fore and hind, here | .61, .63 | .41, .42 | .36, .37 | .23, .24 |
| Measured | .65, .57 | .49, .39 | .46 to .49, .54 | .26, .29 at 9 m/s; .18, .22 at 17 m/s |

Measured: Rhodin et al. 2022 ([10.3390/ani12213053](https://doi.org/10.3390/ani12213053)), Clayton 1994 ([10.1111/j.2042-3306.1994.tb04375.x](https://doi.org/10.1111/j.2042-3306.1994.tb04375.x)) and 1995 (PMID 7574149),
St George et al. 2023 ([10.3390/ani13111755](https://doi.org/10.3390/ani13111755)), Witte et al. 2006 ([10.1242/jeb.02518](https://doi.org/10.1242/jeb.02518)), Deuel and Park 1993 ([10.1159/000147440](https://doi.org/10.1159/000147440)); landings of canter and
gallop read from Muybridge's plates (error: one frame of 15 to 23). Strides are shorter than measured because these horses are ponies of 1.34 to 1.50 m.

## The Horseman, three peoples

[P]: seen in a picture that was opened. [R]: read in a page or museum record that was opened. [K]: general knowledge, not confirmed by a source here. Sizes marked [K] are estimates.

### Mediterranean: Roman eques, about 120 to 100 BC

| What | As built | Source |
|---|---|---|
| Helmet | Boeotian: a hat of bronze with its brim folded down, tail of horsehair from a holder | [R] Wikipedia, "Boeotian helmet"; crest [P] Ahenobarbus relief |
| Mail | To the thigh, open in front and behind for the saddle, doubled on the shoulders, hooked on the chest | [P] relief (mail by drilled dots); [R] in use by about 150 BC |
| Tunic, cloak, bare legs, low boots | Wool, cloak pinned on the right shoulder | [P] relief |
| Shield | Round, 80 cm, gently domed, boss with rays | [P] denarius of Torquatus, where it measures 85 to 90 cm |
| Spear | 2.35 m, leaf head, spike | [P] denarius; length [K] |
| Seat | On a cloth with girth, breast strap and crupper; no tree, no stirrups | Both pictures show a bare back; the cloth is our choice, for the nation's colour |
| Horse | Bay and chestnut, 1.40 m, short mane, long loose tail | [P] relief, denarius |
| Bridle | One rein, discs where straps cross, jointed bit with round cheek plates | [P] discs: bridle of the Mausoleum horse |

### East Asia: Qin to early Han, about 210 to 150 BC

| What | As built | Source |
|---|---|---|
| Cap | Small, round, hard, tied under the chin | [P] cavalryman of pit 2, three photographs |
| Armour | Sleeveless, neck to waist, no guards on the shoulders; square lames above, smaller rows below the chest, laces orange-red | [P] |
| Coat | Flared, to the knee, narrow sleeves with turned white cuffs; trousers white | [P] painted riders of Yangjiawan. Their coat is red; here it has the nation's colour |
| Saddle | Low quilted pad, higher at both ends, on a cloth with a scalloped edge; leaves at the sides; girth, second cinch, crupper. No tree, no stirrups, no breast strap | [P] |
| Weapons | Long spear with tassel; halberd (ji); straight sword with a ring of bronze at its throat | All weapons are missing on the figures: [K] |
| Horse | Dun and dark bay, 1.34 m, mane cut, forelock parted in two curls, tail in a long thin plait to the hocks | [P] |
| Bridle | Curved cheek bars, forked cheek straps, toggles | [P] shape of the bars; toggles [K] |

### Near East: Achaemenid, about 400 to 330 BC

| What | As built | Source |
|---|---|---|
| Cap | Soft, yellow, its top slumped forward, flaps over chin and mouth | [P] Alexander Sarcophagus (colour reconstruction), Altikulac |
| Armour (first rider) | Smooth red-brown corselet with shoulder flaps, tall guard behind neck and head, belt, two rows of pale strips | [P] Altikulac, battle |
| Coat and cloak (second rider) | Long sleeves, blue band down the front and around the hem, belt; cloak flying behind | [P] both |
| Trousers and shoes | Yellow; blue-grey with a pale strap | [P] Alexander Sarcophagus |
| Weapons | Spear 2.15 m, or two javelins of 1.75 m; akinakes on the right thigh | [P] spear, dagger; lengths [K] |
| Saddle cloth | To the lower barrel, double line along its border, nine pointed tongues along the rear edge. No saddle, no stirrups | [P] both sarcophagi |
| Horse | Chestnut and dappled white, 1.50 m, heavy neck, cut mane, forelock bound in a tuft, tail knotted up | [P]; height [K] |
| Bridle | S-shaped cheek bars in forked straps | [P] Pazyryk 1 |

### The chariot, two peoples

`chariot.py`. [S]: a source that was opened, [P] and [K] as above.

| What | As built | Source |
|---|---|---|
| Car | Floor a D, 1.00 by 0.50 m, plaited of rawhide thongs in a frame of bent wood; one bent hoop as its rail, 0.70 to 0.75 m high, dipping between the front and the rear posts; three thin uprights | [S] floor of Tutankhamun's state chariot 1.02 by 0.44 m; [P] Florence, Tutankhamun's light car, the replica at Hildesheim; height [K] |
| Axle | Under the rear edge of the floor, so that the crew stand ahead of it | [P] all of them |
| Wheels | 0.92 m, six spokes, each of two halves that bend over into the next at the nave; a long nave, a rim of two pieces lapped and bound, a tyre of hide, linchpins | [P]; the small car at Florence has 0.74 m [S]; larger ones 0.90 to 1.0 m [K] |
| Pole | Runs under the floor, rises in a double bend before it and then straight to the yoke; two thin braces from the rail | [P] Hildesheim, Tutankhamun |
| Yoke | Bent twice, its ends curled back with knobs of alabaster, pegged and lashed | [P] Florence |
| Harness | A forked yoke saddle astride each neck on a pad, a broad breast band, a girth; reins through rings of the yoke saddle. No collar, no traces | [P] Tutankhamun's yoke saddles, the reconstruction at Milwaukee |
| Chariot Archer (Levant) | Bare wood and rawhide, an apron of painted hide; driver with a waisted square shield, archer in a corselet of bronze scales, both bearded, a band around the hair | The same vehicle as in Egypt, which took it from there [S]; dress [K] |
| War Chariot (Egypt) | Gilt shell with painted panels, bow case and quiver crossed on the right side, plumes, blinkers, long striped horse cloth, a sun disc on the yoke; driver bare-chested with crossed bands and a round-topped shield | [P] Milwaukee, Yuya's chariot; shield and bands [K] |

One horse is modelled and baked and stands there twice, mirrored, so the two go with opposite legs. They share the bones of trunk and legs; each has its own neck. With car, axle, driver, archer, string and arrow that makes 48 bones, all the shader takes.
The car turns on its axle as the yoke goes up and down with the withers, and the wheels roll by the way covered.

### When there were saddles and stirrups

| | |
|---|---|
| Stuffed saddle without a tree | Yanghai 727 to 396 BC; Pazyryk 5th to 3rd century BC; Qin about 210 BC |
| Cloth or bare back | Greece, Persia, Italy until the 1st century BC |
| Saddle with four horns | Rome, from the 1st century BC |
| Stirrups | First pictures in China, AD 302 (one, to mount) and 322 (a pair); oldest pair kept, AD 415; Europe from the late 6th century |

So no rider of the ancient and classical eras in this project has stirrups.

## What it looks like

| | |
|---|---|
| The horse beside a photograph | [bay Arabian](../screenshots/unit-models/mounted/horse-beside-photo.jpg), [old grey of Iberian build](../screenshots/unit-models/mounted/horse-grey-beside-photo.jpg) |
| In the owner's crop, before and after | [waxy horse](../screenshots/unit-models/mounted/waxy-before-after.jpg) |
| Coats and builds | [eight coats](../screenshots/unit-models/mounted/coats.jpg), [seven builds in clay](../screenshots/unit-models/mounted/builds.jpg) |
| Gaits beside Muybridge, frame by frame | [walk](../screenshots/unit-models/mounted/gait-walk.gif), [trot](../screenshots/unit-models/mounted/gait-trot.gif), [canter](../screenshots/unit-models/mounted/gait-canter.gif), [gallop](../screenshots/unit-models/mounted/gait-gallop.gif) |
| Reference sheets | [Mediterranean](../screenshots/unit-models/mounted/sheet-mediterranean.jpg), [East Asia](../screenshots/unit-models/mounted/sheet-eastasia.jpg), [Near East](../screenshots/unit-models/mounted/sheet-neareast.jpg) |
| For the phone: mesh, colours, relief | [wireframes and pictures](../screenshots/unit-models/mounted/low.jpg) |
| Actions from the side, from ahead, from above | [Mediterranean](../screenshots/unit-models/mounted/actions-mediterranean.jpg), [East Asia](../screenshots/unit-models/mounted/actions-eastasia.jpg), [Near East](../screenshots/unit-models/mounted/actions-neareast.jpg); [hands](../screenshots/unit-models/mounted/hands.jpg) |
| The chariots: modelled, and beside what they were made after | [War Chariot](../screenshots/unit-models/mounted/sheet-chariot-egypt.jpg), [Chariot Archer](../screenshots/unit-models/mounted/sheet-chariot-levant.jpg), [for the phone](../screenshots/unit-models/mounted/low-chariots.jpg) |
| The chariots: actions, and the crew at the draw | [Egypt](../screenshots/unit-models/mounted/actions-chariot-egypt.jpg), [Levant](../screenshots/unit-models/mounted/actions-chariot-levant.jpg), [crew](../screenshots/unit-models/mounted/crew-chariot.jpg) |
| The chariots in the game, old and new | [zoom 7](../screenshots/unit-models/mounted/chariot-7.jpg), [zoom 3.5 and 1.2](../screenshots/unit-models/mounted/chariot-far.jpg); films: [standing](../screenshots/unit-models/mounted/chariot-idle-7.gif), [galloping](../screenshots/unit-models/mounted/chariot-walk-5.gif), [shooting](../screenshots/unit-models/mounted/chariot-fight-6.gif) |
| The Horsemen in the game at true pixels of an iPhone 16 Pro, old and new | [three peoples at zoom 7](../screenshots/unit-models/mounted/game-7.jpg), [zoom 3.5 and 1.2](../screenshots/unit-models/mounted/game-far.jpg); films: [standing](../screenshots/unit-models/mounted/game-idle-7.gif), [galloping](../screenshots/unit-models/mounted/game-walk-5.gif), [fighting](../screenshots/unit-models/mounted/game-fight-6.gif), [zoom 3.5](../screenshots/unit-models/mounted/game-idle-3.5.gif), [zoom 1.2](../screenshots/unit-models/mounted/game-idle-1.2.gif) |

Muybridge's trotter goes at a racing pace and flies longer than ours, which trots at 3.4 m/s; the order and place of the hooves are the same.

### What it costs

| | Older generator (Mediterranean) | First one from Blender | Mediterranean | East Asia | Near East | Chariot Archer | War Chariot |
|---|---|---|---|---|---|---|---|
| Triangles of the unit, near | 24,638 | 44,711 | 35,501 | 34,426 | 33,738 | 29,018 | 29,394 |
| From afar | 4,480 | 4,400 | 4,392 | 4,483 | 4,489 | 4,500 | 4,500 |
| Mesh and clips, KB | 430 | 386 | 352 | 336 | 340 | 297 | 304 |
| Colours, ASTC 6x6, KB | none | 910 with relief | 682 (1536 x 768) | the same | the same | 611 (1024 x 1024) | the same |
| Relief, hollows and gloss, KB | none | | 307 (1024 x 512) | the same | the same | 341 (768 x 768) | the same |
| Draw calls for each kind in sight, near | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

A field of 60 Horseman units (120 horses and riders) at Full quality on 2622 x 1206, what units add to the map:

| Zoom | Triangles, old | Triangles, new | Calls for units, old and new | All calls, old and new |
|---|---|---|---|---|
| 1.2 | 208,447 | 258,285 | 8, 6 | 68, 66 |
| 3.5 | 438,888 | 446,751 | 93, 93 | 109, 109 |
| 7 | 331,368 | 339,744 | 45, 45 | 53, 53 |

For 180 units the meshes from afar are 3 times those of the first line, 775,000 triangles; only the ones on screen are drawn. The measurements are from the desktop window; **nobody has measured a frame on the phone.**

### What was checked

| Check | Result |
|---|---|
| Clashes and slipping hands in 854 poses of all clips, each people (`mounted_tests.py`, limit 9 mm in the hand) | Mediterranean 3: the tail 3.6 cm in the thigh in the walk, shins 3.9 and 4.8 cm in the horse as it falls. East Asia 3: shins 2.6 cm in the gallop, 3.5 and 4.0 as it falls. Near East 1: the second javelin 1.8 cm in the coat in the thrust |
| Chariots: hooves and wheels on the ground in 16 moments of each clip | Within 1.4 cm, but 3.7 cm for a moment when it is struck. Between canter and gallop hooves sank up to 5 cm; mended in `Gaits.kt`, with tests. **Clashes of crew, car and harness were only looked for by eye,** in the sheets of all actions |
| Spear, shield and reins in the hand | 6 to 8 mm in the skin, which is how soft a palm is; [close-ups of each hand](../screenshots/unit-models/mounted/hands.jpg) |
| `scripts/preflight.sh`, 2 January 2027 | 1,873 tests, none failed but the one that depends on the machine (`LocalModTransferServerTest`); RoboVM check, memory over four rounds and all 115 shaders passed; benchmark within its limits. Warnings: texture bindings in `stress` (33 in Balanced, 35 to 37 in Full; the limits are 37 and 41), as every unit built in Blender brings two pictures of its own; `late-zoom` in Full was not built up within 60 seconds on a machine that rendered at the same time |
| Hooves | One that is down goes back as fast as the ground, by construction; seen beside Muybridge frame by frame |
| Two judges who had not seen the work, on the hero picture beside a photograph | Both knew the model at first glance: by tail and mane, then by the coat. Both faults were mended after that; **no third judge has looked since** |

## Pictures that were looked at

Nothing of them is in the game. Commons: "Altar Domitius Ahenobarbus Louvre n3bis" (public domain); "L. Manlius Torquatus Cr295-1" (Johny SYSEL, CC BY 4.0); "Qin Terracotta Cavalryman & Horse, 2011" and "Qin Terracotta Horse & Cavalryman, 2009" (Gary Todd,
CC0); "China.Terracotta statues024" (JoJan, CC BY 3.0); "19" and "21 Western Han Terracotta Soldier of Yangjiawan- Large Cavalryman" (Gary Todd, CC0); "CMOC Treasures of Ancient China exhibit - painted figure of a cavalryman" (Editor at Large, CC BY-SA 2.5);
"Çanakkale Archaeological Museum Phrygian horseman attacking a Greek psiloi" (Panegyrics of Granovetter, CC BY-SA 2.0); "Altıkulaç Sarcophagus hunting scene" (Dan Diffendale, CC BY-SA 2.0); "NAMABG-Colored Alexander Sarcophagus 1" (Marsyas, CC BY-SA 2.5); "Achaemenid cavalry on Alexander Sarcophagus" (G.dallorto after Marsyas, CC BY-SA 3.0);
"Pazyryk carpet" (public domain); "Pazyryk-1, horse harness, saddle and wood shield" (Poudou99, CC BY-SA 4.0); "Scythian saddles" (Wertmann, Stepanova, Taylor and others, CC BY 4.0); "Fragmentary horse from the colossal four-horses chariot group ..."
(Carole Raddato, CC BY-SA 2.0); "Arabian Purebred Stallion 0001" (Alexander Kastler, CC BY 2.5); "Horse December 2014-3" (Alvesgaspar, CC BY-SA 4.0). Muybridge, Animal Locomotion, plates 574, 576, 579, 582 (public domain) and Wellcome Collection V0048729, V0048735,
V0048736, V0048752, V0048753 (CC BY 4.0).

For the chariots: "XVIII dinastia, carro da guerra o da caccia, xv secolo ac. 01" and "03" (Sailko, CC BY 3.0); "Egyptian chariot Florence" (Khruner, CC BY-SA 3.0); "Chariot of Tutankhamun" (Heidi Kontkanen, CC BY-SA 2.0); "Chariot of Yuya from Tomb KV46"
(Vera Zavaritskaya, CC BY-SA 2.0); "Milwaukee Public Museum January 2023 01" and "03" (Michael Barera, CC BY-SA 4.0); "RPM Ägypten 001", Hildesheim (Einsamer Schütze, CC BY-SA 3.0).

