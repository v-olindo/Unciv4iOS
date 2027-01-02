# Mounted and animal-borne units

Branch `claude/units-mounted`. Everything here is modelled in Blender by the scripts of [tools/models3d/studio](../../../tools/models3d/studio/README.md).

**Done:** the horse; the Horseman of the Mediterranean, of East Asia and of the Near East (two different riders on two different horses each). **Still from the older generator:** every other mounted unit, see the end.

## The horse

| Part | File | How |
|---|---|---|
| Body | `horse_sculpt.py` | Starts from "1801005 - Ping Pong", a ZBrush sculpt of a real horse by artylobster (CC BY 4.0). Its clay mane, tail and ears are taken off and the skin beneath is closed, ears are modelled anew, the face keeps every detail of the sculpt; a clean quad cage of 26,000 faces is fitted to it |
| Skeleton | `horse_rig.py` | 30 bones: trunk, loins, two for the neck, head, ears, two for the tail; blade, upper arm, forearm, cannon, pastern, hoof; thigh, gaskin, cannon, pastern, hoof. IK for four hooves, with poles for knees and hocks |
| Gaits | `horse_gaits.py`, `gaits.json` | Curves of the limbs measured from three animations by creatureanimator (CC BY 4.0), timing from published measurements (below); a hoof that is down goes back exactly as fast as the ground |
| Peoples' horses | `horse.py`, `BUILDS` | mediterranean 1.40 m, steppe 1.34, nisean 1.50, arabian 1.47, iberian 1.53, destrier 1.52, remount 1.55: lengths of legs and cannons, bone, trunk, croup, neck and head |
| Coats | `horse_coat.py` | bay, dark bay, chestnut, black, grey, white, dun, palomino as data: colours of body, back, belly, points and hair; dun with its stripe and bars, dapples, white legs to a given height, star to blaze |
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

### When there were saddles and stirrups

| | |
|---|---|
| Stuffed saddle without a tree | Yanghai 727 to 396 BC; Pazyryk 5th to 3rd century BC; Qin about 210 BC |
| Cloth or bare back | Greece, Persia, Italy until the 1st century BC |
| Saddle with four horns | Rome, from the 1st century BC |
| Stirrups | First pictures in China, AD 302 (one, to mount) and 322 (a pair); oldest pair kept, AD 415; Europe from the late 6th century |

So no rider of the ancient and classical eras in this project has stirrups.

## Pictures that were looked at

Nothing of them is in the game. Commons: "Altar Domitius Ahenobarbus Louvre n3bis" (public domain); "L. Manlius Torquatus Cr295-1" (Johny SYSEL, CC BY 4.0); "Qin Terracotta Cavalryman & Horse, 2011" and "Qin Terracotta Horse & Cavalryman, 2009" (Gary Todd,
CC0); "China.Terracotta statues024" (JoJan, CC BY 3.0); "19" and "21 Western Han Terracotta Soldier of Yangjiawan- Large Cavalryman" (Gary Todd, CC0); "CMOC Treasures of Ancient China exhibit - painted figure of a cavalryman" (Editor at Large, CC BY-SA 2.5);
"Çanakkale Archaeological Museum Phrygian horseman attacking a Greek psiloi" (Panegyrics of Granovetter, CC BY-SA 2.0); "Altıkulaç Sarcophagus hunting scene" (Dan Diffendale, CC BY-SA 2.0); "NAMABG-Colored Alexander Sarcophagus 1" (Marsyas, CC BY-SA 2.5);
"Pazyryk carpet" (public domain); "Pazyryk-1, horse harness, saddle and wood shield" (Poudou99, CC BY-SA 4.0); "Scythian saddles" (Wertmann, Stepanova, Taylor and others, CC BY 4.0); "Fragmentary horse from the colossal four-horses chariot group ..."
(Carole Raddato, CC BY-SA 2.0); "Arabian Purebred Stallion 0001" (Alexander Kastler, CC BY 2.5); "Horse December 2014-3" (Alvesgaspar, CC BY-SA 4.0). Muybridge, Animal Locomotion, plates 574, 576, 579, 582 (public domain) and Wellcome Collection V0048729, V0048735,
V0048736, V0048752, V0048753 (CC BY 4.0).

