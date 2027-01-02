# Unit models

The owner, about the remodelled [Mount Fuji](screenshots/wonders/MountFuji-moment-after.jpg): "That's the kind of quality I'm looking for across the board with our 3D models." Earlier: units are "blocky and without detail".
This is the plan and the record for units. How models are built: `tools/models3d/README.md`. How they move: [Unit-locomotion.md](Unit-locomotion.md).

**State: the ten units of the first hour are modelled in Blender**, one by one, each in a file of its own: [tools/models3d/studio](../../tools/models3d/studio/README.md). Made that way: **28** of the 730 model files, as the peoples of Northern, Eastern and Mediterranean
Europe wear the same as the general version (Spearman, Swordsman and Horseman: Mediterranean only). Still from the older generator: **702**, among them these ten units for other peoples.

[All ten in the game, before and after](screenshots/unit-models/studio/Ten-before-after.jpg) at zoom 3.5, [closest, at zoom 7](screenshots/unit-models/studio/Ten-at-7.jpg), both in real pixels of an iPhone 16 Pro (2622 x 1206), Full quality, no lens;
[beside Mount Fuji](screenshots/unit-models/studio/Ten-beside-Fuji.jpg). High mesh, phone mesh, wires and baked maps: [on foot, civilian](screenshots/unit-models/studio/Modelled-1.jpg), [on foot, armed](screenshots/unit-models/studio/Modelled-2.jpg), [horse, engine, ship](screenshots/unit-models/studio/Modelled-3.jpg).

| | Who they are | Films in the game, zoom 3.3 to 3.5, left before, right now |
|---|---|---|
| **Settler** | A family of three: man with pack frame, rolled hide, sack and jar; woman with kerchief, braid and basket; lad with a carrying pole | [waiting](screenshots/unit-models/studio/Settler-idle.gif), [walking](screenshots/unit-models/studio/Settler-walk.gif) |
| **Worker** | Two of three: mattock, spade or pick; straw hats, leather apron, neck cloth | [waiting](screenshots/unit-models/studio/Worker-idle.gif), [walking](screenshots/unit-models/studio/Worker-walk.gif) |
| **Scout** | Two of three: spotted deer skin, wool cap, satchel, spear, hare | [waiting](screenshots/unit-models/studio/Scout-idle.gif), [walking](screenshots/unit-models/studio/Scout-walk.gif) |
| **Warrior** | Hide kilt with fringe, pelt, stone axe or studded club, hide shield | [waiting](screenshots/unit-models/studio/Warrior-idle.gif), [running](screenshots/unit-models/studio/Warrior-walk.gif), [fighting](screenshots/unit-models/studio/Warrior-fight.gif) |
| **Archer** | Bow that bends, string that follows the hand, feathered arrows, quiver, bracer | [waiting](screenshots/unit-models/studio/Archer-idle.gif), [running](screenshots/unit-models/studio/Archer-walk.gif), [shooting](screenshots/unit-models/studio/Archer-fight.gif) |
| **Spearman** | Bronze: crested helmet, disc or plate on riveted straps, wide belt, greaves, round shield | [waiting](screenshots/unit-models/studio/Spearman-idle.gif), [running](screenshots/unit-models/studio/Spearman-walk.gif), [fighting](screenshots/unit-models/studio/Spearman-fight.gif) |
| **Swordsman** | Montefortino helmet with feathers, mail or breast plate, baldric, oblong shield | [waiting](screenshots/unit-models/studio/Swordsman-idle.gif), [running](screenshots/unit-models/studio/Swordsman-walk.gif), [fighting](screenshots/unit-models/studio/Swordsman-fight.gif) |
| **Horseman** | Two of three riders, on one skeleton with their horse: saddle cloth, girth, breast strap, bridle with a bit, reins; no stirrups and no saddle | [waiting](screenshots/unit-models/studio/Horseman-idle.gif), [riding](screenshots/unit-models/studio/Horseman-walk.gif), [fighting](screenshots/unit-models/studio/Horseman-fight.gif) |
| **Catapult** | Onager with skein, washers, winch, cushion and sling; a crew of two who push at a bar | [waiting](screenshots/unit-models/studio/Catapult-idle.gif), [rolling](screenshots/unit-models/studio/Catapult-walk.gif) |
| **Trireme** | Planked hull, ram with three fins, 68 oars, 24 rowers, four marines, helmsman, two sails | [waiting](screenshots/unit-models/studio/Trireme-idle.gif), [rowing](screenshots/unit-models/studio/Trireme-walk.gif), [ramming](screenshots/unit-models/studio/Trireme-fight.gif) |

The trireme of this table was made while the ship session made another ([units/naval/Trireme.md](units/naval/Trireme.md)): all three rows with 170 oars, 62 rowers, sails that fill. That one is in the game; `studio/trireme.py` still builds the other.

What they are modelled after is listed below under "References".

### Nothing through anything

The owner: "Clipping appears to be one of the biggest issues here. Doesn't Blender have physics sim to help here?" It has, and it is used now: every garment, belt end, kerchief, cape, apron, sail, and the guide strands of hair and beard are simulated, in the order in
which somebody would dress, each on top of all before it. How: [README](../../tools/models3d/studio/README.md), "Nothing through anything". Then three checks look at the finished phone meshes in every clip, which is where most of it came from:

| Check | What it found | Now |
|---|---|---|
| `layers.py`: does what is covered show through, in cm2 of the worst moment | Girth and saddle cloth 138, hair and linen up to 99, cloak 27 | 38 for a single moment (a rider's cloak as he thrusts), 35 (a shoulder through long hair when struck), all else 22 or less. While sitting up to 47: a wedge of thigh shows at the hip, like a slit |
| `clash.py`: hands, weapons and tools against the body | Draw of the archer through his head, staff through a leg | No weapon goes through anybody. Hands that rest on a belt sink in by up to 1.9 cm; the lad's pole touches his neck when he is struck (4 cm); a staff or spear brushes a skirt in one moment (settler walking, spearmen struck) |
| `together.py`: do two people of a unit stand in each other, 60 units facing eight ways | 25 to 49 of 100 pairs of settlers, up to 78 of spearmen fighting | Less than 0.4 of 100 pairs, and 5.5 of spearmen: a levelled spear reaches past the next man |

The places of the people in their group are further apart for that, and `Figure.looseFormation` shifts them less.

Three faults that looked like the models and were not:

- **Wood grain on linen, wax on skin, plastic on bronze.** The pattern of cloth, leather and metal that older units repeat all over themselves was still laid over the new ones, stretched, and changed their gloss: `grain` and `relief` were worked out before the patterns
  were switched off. Two lines in `Map3DShaders.kt`.
- **Hair like parquet:** the locks were laid on at a slant of up to 70 degrees at the back of the head, and folded within triangles (`maps.tufts`, `maps.onto_swatch`).
- **Eyes without an iris:** 80 triangles shared 90 pixels. They have one piece each now.

### What it costs

| | Close, all three outfits: triangles | From afar, stored | File | Its pictures, on the GPU only past zoom 3.5 |
|---|---|---|---|---|
| Settler | 32,104 | 4,110 | 290 KB | 0.72 MB |
| Worker | 27,781 | 4,114 | 256 KB | 0.72 MB |
| Scout | 35,080 | 4,093 | 320 KB | 0.72 MB |
| Warrior | 42,753 | 4,307 | 407 KB | 0.72 MB |
| Archer | 38,703 | 4,280 | 365 KB | 0.72 MB |
| Spearman | 37,004 | 4,100 | 337 KB | 0.72 MB |
| Swordsman | 35,606 | 4,096 | 322 KB | 0.72 MB |
| Horseman | 44,711 | 6,583, of which 4,400 are seen | 386 KB | 0.89 MB |
| Catapult | 24,394 | 4,444 | 247 KB | 0.95 MB |
| Trireme | 32,280 | 4,373 | 162 KB | 0.95 MB |

Limits, checked by `Map3DTests`: 45,000 close, 7,200 stored and 4,500 seen from afar, 24 bones. The folder of units grew from 35 to 45 MB. At most 2 MB of pictures in Balanced (two kinds of unit), 4 MB in Full (five), none in Economy.


**Are pictures worth it?** The same Warrior [with pictures and with the same colours in the corners of its triangles](screenshots/unit-models/studio/Warrior-pictures-or-not.jpg), at the closest zoom in real pixels of an
iPhone 16 Pro, and [four times enlarged](screenshots/unit-models/studio/Warrior-pictures-or-not-enlarged.jpg). In ASTC, as the materials of buildings are stored. Devices that do not take them, and Economy quality, show the colours in the corners.

Light is that of `claude/pbr-foundation` ([PBR-materials.md](PBR-materials.md), "Units"), with a gloss map, and with metal that mirrors a meadow, hills and the sky instead of a smooth gradient.

Measured on a desktop driver; nothing of this has been seen on a phone. Weak: a wedge of thigh at the hip of those who sit; fur and long hair of the same man run into each other, which only shows in numbers;
rowers have no faces to speak of (620 triangles each) and are left out from afar; the trireme shows less of its nation's colour than the old one, which had a striped sail and a flag.

## Closer, for whoever wants to look

The owner: "We can allow zoom if the user so chooses." Up to zoom 3.5 everything is as it was. Whoever pinches on comes as close as 7 (`Map3DView.MAX_ZOOM`): the camera comes down from 44 to 35 degrees, units grow as fast as the land, and a
man is some 200 pixels tall on an iPhone 16 Pro instead of 100. No setting: unused, it costs nothing. All of these are true pixels of that phone, without a lens: [waiting](screenshots/unit-models/studio/True-idle-7.gif) and
[running](screenshots/unit-models/studio/True-walk-7.gif) at 7, [fighting](screenshots/unit-models/studio/True-fight-7.gif) at 6.5, [at 3.5](screenshots/unit-models/studio/True-idle-3.5.gif), [at 1.2](screenshots/unit-models/studio/True-idle-1.2.gif),
[with and without pictures at 7](screenshots/unit-models/studio/Zoom7-pictures-or-not.jpg), [a city at 7](screenshots/unit-models/studio/Zoom7-city.jpg), [a late game at 7](screenshots/unit-models/studio/Zoom7-late.jpg).

Pictures of units are read only beyond 3.5, for units in view, the nearest first, one a frame; they fade in over a third of a second and go again on the way out or 90 frames after their unit left the view. At most 2 MB in Balanced and 4 MB in Full, which
is two and five kinds of unit; others keep the colours of their mesh. None in Economy. Full quality, measured with the first Warrior, whose pictures took 0.57 MB (0.72 MB now):

| | Draw calls of units / all | Triangles of units / all | Pictures |
|---|---|---|---|
| 1 unit, zoom 7 | not listed apart / 18 | not listed apart / 156,704 | 0.57 MB |
| 40 units on neighbouring tiles, zoom 7 (those in view) | 63 / 79 | 335,106 / 483,774 | 0.57 MB, as they are of one kind |
| 180 men in 60 units, zoom 1.2 | 7 / 55 | 153,293 / 369,930 | none |

Ten units were not measured apart: fewer than ten tiles fit into the view at 7.

Seen at 7, for those whom it belongs to: flowers are blocks of pixels; grass and ground are soft; edges of fields are cut off straight and ragged on bare ground; people at work in fields are pegs with a cone; the gilded roof of the American palace is flat yellow;
city banners cover much of the town; a worker is as tall as a three-storey house, as units are out of proportion on purpose. Units of the older generator show their plain hands and faces.

**Shared by all:** [a horse](screenshots/unit-models/studio/Horse.jpg) sculpted from its muscles, with IK for four feet and [canter and trot](screenshots/unit-models/studio/Horse-gaits.jpg) (and a walk);
[seven builds and a face for everybody](screenshots/unit-models/studio/Faces.jpg), by descent. The gaits follow general knowledge of how horses move, not measured footage.

Wrists, elbows and knees are measured in every frame (`studio/wrists.py`, `PosesTest`), after the owner saw a wrist that no one could bend that way.

# Before Blender: the older generator

What follows is the record of the two stages made with `tools/models3d/*.py`, which still makes all units that are not in the table above, and these ten for peoples outside Europe.

## Stage 1 at a glance

[All ten, before and after](screenshots/unit-models/stage-1.jpg): closest zoom before and after, default zoom before and after, in real pixels of an iPhone 16 Pro (2622 x 1206), Full quality.
[For fourteen nations](screenshots/unit-models/after/cultures.jpg). [Next to Mount Fuji](screenshots/unit-models/after/beside-fuji.jpg). [Beside a city, before and after](screenshots/unit-models/after/beside-a-city.jpg).

## What was wrong

The detailed meshes already had 6,000 to 15,000 triangles a figure, sculpted and with baked shadows. More triangles were not what was missing. Measured and seen at phone size:

1. **Size.** Figures shrank as fast as the camera came closer (`zoom^-0.95`), so a soldier was some 75 of 1,206 pixels tall at *every* zoom. Going closer never showed more. Fuji fills a third of its picture.
2. **Everybody was the same man.** Settler, Worker, Scout, Warrior and Archer of a culture wore the same dress in the same colour; only the badge told them apart.
3. **Equipment thinner than what can be seen.** Axe, bow, spear and oars were true to life and so one or two pixels wide.
4. **Blotches.** The pattern of cloth had strong light and dark patches of 5 to 25 cm. On a pale tunic that looked like granite.
5. **No secondary forms where they would show:** an empty deck and matches for oars on the trireme, a bare frame for a catapult, no harness on the horse.
6. **Single figures** for settlers and workers, who are on screen all game.

## What was done

- **Size:** up to zoom 2 as before. Closer than that figures shrink more slowly (`Map3DView.UNITS_GROW_ZOOM`), so that at the closest zoom they are about 1.4 times as large on the screen as before (about 108 pixels). They are still smaller against the land than at zoom 2. One line to turn back if it is not liked beside cities.
- **A cloth for each role** (`cultures.ROLES`): undyed wool is cream for settlers, ochre for workers, green for scouts, brown for warriors. The nation's colour stays on cloaks, sashes, shields, crests, sails.
- **Gear** is drawn 10 to 22% larger than life (`Figure.gear`) and has more mass: `tools/models3d/early.py`.
- **People of a group differ by what they do**, not only by a hat: each of the three outfits of a model can carry other things. Same skeletons, clips, bones and attachment points as before.
- **Calmer cloth:** only the red channel of `Surface.png` changed. No shader was touched.
- **Shields from afar.** In the crowd (see [3D-architecture.md](3D-architecture.md)) every shield of the game showed bare wood: faces that look down were left out, and in the model the arm hangs, so that the front of a shield looks at the ground. Arms are exempt now (`FarShape.of`, `raised`), which gives all nations their painted shields back at the distance most of the game is played from. [Before and after, below the default zoom, enlarged](screenshots/unit-models/after/from-afar.jpg).

## References

Read for form, colours and what makes a thing recognisable. No picture is in this repository and nothing was taken from any game. Looked at: the text and lead pictures of the Wikipedia articles named here. Wikimedia throttled this machine (HTTP 429), so there was no browsing through Commons. Other sites only through the summaries of web search; statements that come from there are marked (s).

| Unit | What the sources say | In the model |
|---|---|---|
| **Settler** | Loads on a [carrying pole](https://en.wikipedia.org/wiki/Carrying_pole) with a basket at either end (picture). [Petasos](https://en.wikipedia.org/wiki/Petasos): broad hat of farmers and travellers. Ötzi's pack was a bent hazel rod with two boards and a sack (s, [South Tyrol Museum](https://www.iceman.it/en/oetzi/equipment)) | A family of three: pack frame with rolled tent, sack and pot, and a staff; a woman in a long skirt with a basket on her head or her back, by culture; a yoke with basket and jar |
| **Worker** | [Mattock](https://en.wikipedia.org/wiki/Mattock) (picture). Wooden spades with iron edges: general knowledge, not looked up | Two people: one with the tool of the region, the other with a trunk on the shoulder and an axe, or a spade. Metal only where the culture has it. Leather aprons, but not where it is hot |
| **Scout** | Quiver, pouch and hide clothing of [Ötzi](https://en.wikipedia.org/wiki/%C3%96tzi) | Green cloth, spotted deer hide round the shoulders, scarf, satchel, a hare on the belt, long spear |
| **Warrior** | Ötzi: clothes of strips of hide sewn together, copper axe set in a knee of wood | Wolf's pelt with paws, strips of hide, nation's cloth through the belt, big axe or studded club, painted hide shield. Other cultures keep their own weapon and dress, drawn larger |
| **Archer** | [Quivers](https://en.wikipedia.org/wiki/Quiver) (picture): open mouth, arrows standing high | Thicker bow with horn tips, quiver whose fletchings stand over the shoulder, bracers |
| **Spearman** | Southern Italy, 5th to 4th century BC: breastplate of three discs worn with greaves (s, [Triple-disc cuirass](https://en.wikipedia.org/wiki/Triple-disc_cuirass)) | That breastplate, greaves, crested helmet; for all cultures a blade as long as a forearm with a pennon |
| **Swordsman** | [Scutum](https://en.wikipedia.org/wiki/Scutum): oblong and convex at first, 76 x 120 cm, two layers of wood under canvas and calfskin, iron edge and boss. [Montefortino helmet](https://en.wikipedia.org/wiki/Montefortino_helmet): bowl with a knob, cheek pieces (picture). Mail, sword and that helmet for hastati (s, [Hastati](https://en.wikipedia.org/wiki/Hastati)). Three feathers: from Polybius by general knowledge, not confirmed by what was read | All of it, with the edge in bronze instead of iron so that it can be seen |
| **Horseman** | [Roman cavalry](https://en.wikipedia.org/wiki/Roman_cavalry): light spear, small round shield of ox hide; straps across the chest and under the tail with metal discs, long horsecloth (picture; s, [Xanten phalerae](https://en.wikipedia.org/wiki/Xanten_Horse-Phalerae)) | Chest and tail straps with discs and pendants, round shield, mail for the three European groups |
| **Catapult** | [Onager](https://en.wikipedia.org/wiki/Onager_(weapon)): two heavy side beams with crossbeams, one arm in a skein of sinew, later with a sling; the arm strikes a beam, chaff softens the blow (s; picture) | All of it, with washers, winch, handspikes and stones. **Wheels** are not in the sources read: they are there because the game rolls it along |
| **Trireme** | [Trireme](https://en.wikipedia.org/wiki/Trireme), [Olympias](https://en.wikipedia.org/wiki/Olympias_(trireme)): 36.9 m long, 5.5 m with its outriggers; 170 oars in three rows; two masts with square sails; painted eyes; [ram](https://en.wikipedia.org/wiki/Naval_ram) with three fins (picture) | All of it; 25 oars a side instead of 85, rowers under a narrow deck, curled stern. Some 1.6 times too wide for its length, or it would not fit a tile |

Dress of the other thirteen groups of cultures is that of before (`tools/models3d/REFERENCES.md`); skirts, head cloths and ways of carrying of their women are from general knowledge.

### Stage 2

From the summaries of web search over the pages named (Wikimedia refused pictures and texts to this machine with HTTP 429 during the whole stage; other pages were not opened one by one). **(g)**: general knowledge, not confirmed by anything read.

| Unit | What the sources say | In the model |
|---|---|---|
| **Battering Ram** | The Huns before [Naissus](https://en.wikipedia.org/wiki/Battle_of_Naissus): beams with heads of metal hung from chains, on wagons, crews behind screens of wicker and hides | All of it. The horned skull on the gable is invented |
| **Ballista** | Carts with bolt throwers on Trajan's Column; springs in cases of bronze ([carroballista](https://en.wikipedia.org/wiki/Carroballista), [Roman artillery](https://www.worldhistory.org/article/649/roman-artillery/)) | Two skeins in a frame plated with bronze, slider, winch, bolts in a case. The frame is that of the older, wooden kind. Four wheels, where the column has two: the skeleton has two axles |
| **Persian Immortal** | [Glazed bricks of Susa](https://www.britishmuseum.org/collection/image/574786001): robe with patterns, twisted fillet round the head, spear, quiver, bow | Robes in yellow, white and orange, silver fruit at the foot of the spear, shield like a violin (g), felt cap instead of the fillet (g) |
| **Hoplite** | | Two with a bell cuirass, one in linen; crested Corinthian helmets, greaves with a ridge (g) |
| **Companion Cavalry** | [Boeotian helmets](https://en.wikipedia.org/wiki/Boeotian_helmet) on the Alexander Sarcophagus, linen or bronze on the body, a xyston of 3 m with a point at both ends, no shield ([Companions](https://en.wikipedia.org/wiki/Companion_cavalry)) | All of it. No source for the leopard skin was found (g) |
| **Cataphract** | [Dura-Europos](https://en.wikipedia.org/wiki/Cataphract): one horse's armour of iron scales, one of bronze; a scratched drawing with mail over the face; lance of some 4 m in both hands | One horse in iron, one in bronze, mail over the face. A small shield on the arm is a liberty of this model: with it the nation's colour is seen |
| **Pictish Warrior** | [Eassie](https://www.historicenvironment.scot/visit-a-place/places/eassie-sculptured-stone/history/), Birsay: small square shields and spears. Painted or tattooed skin is often told and [hardly proven](https://en.wikipedia.org/wiki/Picts) | Both; the paint stays, as it is what the unit is known by |
| **Jaguar** | Suit, shield of feathers, [macuahuitl](https://en.wikipedia.org/wiki/Aztec_warfare); decorated more the more captives were taken | Three coats, from pale to orange |
| **Maori Warrior** | [Taiaha](https://teara.govt.nz/en/traditional-maori-warfare-riri/page-3) of 1.5 to 1.8 m, a short patu at the belt; greenstone is for chiefs | Two with a taiaha, one with a patu of greenstone |
| **Mohawk Warrior** | Hair cut to a strip ([roach](https://en.wikipedia.org/wiki/Roach_(headdress))). Clubs, leggings and paint were not in what was read (g) | As before, larger, with tomahawk or ball-headed club |
| **Slinger, Atlatlist** | Slings of [braided llama wool](https://brooklynmuseum.org/opencollection/print/object/124496); Maya figurines in [quilted cotton](https://www.clevelandart.org/print/art/1963.93), dart throwers with feathers | Two-coloured sling with a stone in its cradle, bag of stones; darts as long as a man, one of three in quilted cotton |
| **War Chariot, Chariot Archer** | [Six spokes](https://www.metmuseum.org/art/collection/search/571749), driver and archer | Nave caps, quivers on the car, plumes, better horses |
| **Quinquereme** | Some 45 m long, oars perhaps in three rows with two men to some oars ([Hellenistic warships](https://en.wikipedia.org/wiki/Hellenistic-era_warships)); up to 120 marines on Roman ones | Marines, hatches, spears in racks, bolt thrower on the foredeck. **Two rows of oars, not three** |
| **Dromon** | Two banks of oars, lateen sails, castles, a [siphon tipped with bronze at the bow](https://en.wikipedia.org/wiki/Dromon), a spur above the water instead of a ram | All of it; jars behind the siphon are invented |
| **Great Engineer** | [Groma](https://en.wikipedia.org/wiki/Groma_(surveying)): staff, cross and four plumb lines, one found at Pompeii | Carried by all cultures, though it is Roman |
| Barbarians, other great people, clergy, boats | | Designed for this game, of no certain people (g) |

## What it costs

Triangles of a whole unit: close with all outfits, of which each figure wears one; from afar what its people show at most; bytes of one mesh on the GPU, shared by all units that use it. Mediterranean versions, before / after:

| Unit | People | Close | From afar, shown | In the crowd, shown | Close mesh, KB | Far mesh, KB |
|---|---|---|---|---|---|---|
| Warrior | 3 / 3 | 28,848 / 37,065 | 3,444 / 3,837 | 1,755 / 2,172 | 351 / 441 | 59 / 57 |
| Settler | 1 / 3 | 8,940 / 34,482 | 2,987 / 4,461 | 1,292 / 2,574 | 293 / 387 | 85 / 65 |
| Worker | 1 / 2 | 6,561 / 17,062 | 2,988 / 3,962 | 1,212 / 2,034 | 213 / 295 | 80 / 67 |
| Scout | 2 / 2 | 14,764 / 16,368 | 4,476 / 4,470 | 2,202 / 2,232 | 247 / 279 | 62 / 67 |
| Archer | 3 / 3 | 22,518 / 23,688 | 4,464 / 4,476 | 2,433 / 2,652 | 259 / 280 | 47 / 50 |
| Spearman | 3 / 3 | 30,276 / 35,769 | 3,459 / 3,828 | 1,737 / 2,010 | 363 / 421 | 60 / 60 |
| Swordsman | 3 / 3 | 30,693 / 31,035 | 3,984 / 3,681 | 2,154 / 2,088 | 381 / 369 | 51 / 56 |
| Horseman | 2 / 2 | 24,638 / 27,264 | 4,452 / 4,408 | 2,650 / 2,738 | 430 / 462 | 74 / 82 |
| Catapult | 1 / 1 | 12,094 / 20,236 | 2,988 / 2,988 | 1,640 / 1,675 | 395 / 849 | 88 / 100 |
| Trireme | 1 / 1 | 17,579 / 30,206 | 3,037 / 2,505 | 1,290 / 770 | 683 / 1141 | 117 / 87 |

- **Textures: nothing new.** `Surface.png` keeps its size on the GPU. Model files: 33,226 KB before, 33,493 KB now.
- **Draw calls:** settlers and workers are two or three people now, and each person drawn alone is a call. In the largest new game (`stress`, Balanced, landscape, four or five runs each) that took the worst view from 133 to 137 up to 154 to 158, over the limit of 153. So at the usual zoom more than 32 people in view now share one call (`GATHERED_PEOPLE`; it was more than 28 units): 133 to 134. Whoever is drawn in detail stays so.
- The sum of detailed triangles per frame is capped as before (120,000 in Full, 60,000 in Balanced, times the zoom), and a unit still shows at most 4,500 from afar. That limit used to count the clothes nobody wears, too. The three settlers have so little in common that each was left with as few as 267 triangles in the crowd, and had holes; now what is shown counts (at most 4,500), and what is stored has a limit of its own (7,200). `Map3DTests` checks both. So richer models change who is drawn in detail, not how much is drawn.

## Strong and weak, unit by unit

- **Settler.** Strong: nobody takes them for anything else, at both zooms. Weak: three walkers; an ox cart would say more, but needs a skeleton of its own.
- **Worker.** Strong: trunk and tools. Weak: dark aprons at the default zoom; the spade is often hidden behind its owner.
- **Scout.** Strong: unlike the soldiers now. Weak: still two people with spears; hare and satchel cannot be seen at the default zoom.
- **Warrior.** Strong: shields, axes, pelts. Weak: the headband looks a little like a laurel wreath on Romans.
- **Archer.** Strong: quiver. Weak: the bow hangs at the side and is hard to see until they shoot; the weakest of the ten at the default zoom.
- **Spearman.** Strong: bronze, and spears that can be seen. Weak: the breastplate mostly hides behind the shield.
- **Swordsman.** Strong: the shield and the plumed helmets; the best of those on foot. Weak: nation colours that are nearly black (Rome, Denmark) make the shield dark.
- **Horseman.** Strong: shield, harness, lance. Weak: the horse itself is the old one, and its legs are thin and dark.
- **Catapult.** Strong: reads as the real engine close up. Weak: at the default zoom still much like the old one; when it is destroyed its crew falls stiffly with it, as before. Its shot was not filmed in the game: there it has to be set up a turn earlier.
- **Trireme.** Strong: the best of all ten: three rows of oars, rowers, ram, stern. Weak: blades of the oars run into each other at the default zoom.
- **All of them beside Fuji.** Light, material and silhouette are in the same world now. Fuji is still ahead: it has 26,000 triangles on a third of the screen, a soldier is 108 pixels tall at most. Faces are four pixels wide and cannot be more than that.

## Order of what comes next

Worst first, weighted by how often a player sees them. From the sheets below:

1. **Barbarians** (Brute, Skirmisher, Marauder, Galley): in every game, and dark brown lumps. **Embarked units, Work Boats. Battering Ram** (a box). **Great people and Missionary:** single men in the same tunic.
2. Rest of the Ancient and Classical eras: Chariot Archer, Composite Bowman, War Elephant, Ballista, and the nations' own units.
3. Medieval: Pikeman, Crossbowman, Longswordsman, Knight (all nearly black in dark nation colours), **Trebuchet** (cannot be told from a catapult; it should be three times as tall), Galleass.
4. Renaissance and Industrial: Musketman, Cannon, Rifleman, Gatling Gun, Artillery, Lancer, Cavalry; Turtle Ship (only 5,000 triangles).
5. Modern on: Landship and Triplane (1,700 and 3,000 triangles), Machine Gun, Anti-Aircraft Gun, Anti-Tank Gun (dark and low), then infantry; tanks, ships and aircraft are the best of the old ones and come last.

## Inventory

All 127 units of Gods & Kings, which contain the 100 of Vanilla, for Rome or the nation they belong to. Every one has a model of its own name; 45 of them have versions for cultures, nations or later eras as well. Top of each picture: closest zoom; below: default zoom. Aircraft are drawn without the game, as they circle out of the picture there.
[Ancient](screenshots/unit-models/before/0-Ancient.jpg), [Classical](screenshots/unit-models/before/1-Classical.jpg), [Medieval](screenshots/unit-models/before/2-Medieval.jpg), [Renaissance](screenshots/unit-models/before/3-Renaissance.jpg), [Industrial](screenshots/unit-models/before/4-Industrial.jpg), [Modern](screenshots/unit-models/before/5-Modern.jpg), [Atomic](screenshots/unit-models/before/6-Atomic.jpg), [Information](screenshots/unit-models/before/7-Information.jpg).

State before stage 1. No unit has a texture of its own; all share `Surface.png` and the sheet of flags.

| Unit | Era | Only for | Version shown, if not the general one | Triangles of the unit: close / from afar |
|---|---|---|---|---|
| Worker | Ancient |  | Worker-Mediterranean | 6,561 / 2,988 |
| Settler | Ancient |  | Settler-Mediterranean | 8,940 / 2,987 |
| Scout | Ancient |  | Scout-Mediterranean | 14,764 / 4,476 |
| Warrior | Ancient |  | Warrior-Mediterranean | 28,848 / 4,452 |
| Maori Warrior | Ancient | Polynesia |  | 25,626 / 4,452 |
| Jaguar | Ancient | Aztecs |  | 43,971 / 4,428 |
| Brute | Ancient | Barbarians |  | 17,826 / 4,416 |
| Archer | Ancient |  | Archer-Mediterranean | 22,518 / 4,464 |
| Bowman | Ancient | Babylon |  | 22,971 / 4,488 |
| Slinger | Ancient | Inca |  | 17,652 / 4,473 |
| Atlatlist | Ancient | The Maya |  | 18,564 / 4,476 |
| Skirmisher | Ancient | Barbarians |  | 18,822 / 4,413 |
| Chariot Archer | Ancient |  |  | 20,194 / 2,948 |
| War Chariot | Ancient | Egypt |  | 21,381 / 2,949 |
| Horse Archer | Ancient | The Huns |  | 22,850 / 4,470 |
| War Elephant | Ancient | India |  | 21,683 / 2,988 |
| Spearman | Ancient |  | Spearman-Mediterranean | 30,276 / 4,473 |
| Hoplite | Ancient | Greece |  | 30,276 / 4,464 |
| Persian Immortal | Ancient | Persia |  | 21,966 / 4,449 |
| Battering Ram | Ancient | The Huns |  | 11,725 / 2,988 |
| Pictish Warrior | Ancient | Celts |  | 31,695 / 4,476 |
| Marauder | Ancient | Barbarians |  | 18,273 / 4,362 |
| Great Artist | Ancient |  | Great Artist-Mediterranean | 6,091 / 2,988 |
| Great Scientist | Ancient |  | Great Scientist-Mediterranean | 6,463 / 2,983 |
| Great Merchant | Ancient |  | Great Merchant-Mediterranean | 6,699 / 2,988 |
| Great Engineer | Ancient |  | Great Engineer-Mediterranean | 6,281 / 2,987 |
| Great Prophet | Ancient |  |  | 6,688 / 2,966 |
| Great General | Ancient |  |  | 12,030 / 2,970 |
| Khan | Ancient | Mongolia |  | 12,341 / 2,949 |
| Missionary | Ancient |  | Missionary-Mediterranean | 6,441 / 2,987 |
| Inquisitor | Ancient |  |  | 5,141 / 2,982 |
| [Work Boats](units/naval/Work-Boats.md), Blender | Ancient |  |  | 9,076 / 2,922 |
| [Trireme](units/naval/Trireme.md), Blender | Ancient |  |  | 29,917 / 3,635 |
| Quinquereme | Ancient | Carthage |  | 28,801 / 2,990 |
| Dromon | Ancient | Byzantium |  | 21,825 / 3,040 |
| [Galley](units/naval/Galley.md), Blender | Ancient | Barbarians |  | 17,864 / 3,627 |
| Great Admiral | Ancient |  |  | 16,766 / 2,980 |
| Horseman | Classical |  | Horseman-Mediterranean | 24,638 / 4,480 |
| Companion Cavalry | Classical | Greece |  | 23,764 / 4,460 |
| African Forest Elephant | Classical | Carthage |  | 18,156 / 2,999 |
| Cataphract | Classical | Byzantium |  | 27,586 / 4,448 |
| Catapult | Classical |  |  | 12,094 / 2,988 |
| Ballista | Classical | Rome only |  | 13,374 / 2,989 |
| Composite Bowman | Classical |  | Composite Bowman-Mediterranean | 27,171 / 4,476 |
| Swordsman | Classical |  | Swordsman-Mediterranean | 30,693 / 4,476 |
| Legion | Classical | Rome only |  | 35,214 / 4,476 |
| Mohawk Warrior | Classical | Iroquois |  | 34,374 / 4,488 |
| Pikeman | Medieval |  | Pikeman-Mediterranean | 18,738 / 4,353 |
| Landsknecht | Medieval | Germany |  | 32,481 / 4,440 |
| Knight | Medieval |  | Knight-Mediterranean | 21,892 / 4,440 |
| Camel Archer | Medieval | Arabia |  | 21,924 / 4,490 |
| Conquistador | Medieval | Spain |  | 31,606 / 4,462 |
| Naresuan's Elephant | Medieval | Siam |  | 21,178 / 3,000 |
| Mandekalu Cavalry | Medieval | Songhai |  | 24,240 / 4,440 |
| Keshik | Medieval | Mongolia |  | 26,054 / 4,480 |
| Crossbowman | Medieval |  | Crossbowman-Mediterranean | 20,955 / 4,368 |
| Chu-Ko-Nu | Medieval | China |  | 26,235 / 4,485 |
| Longbowman | Medieval | England |  | 19,980 / 4,377 |
| Trebuchet | Medieval |  |  | 11,314 / 2,984 |
| Hwach'a | Medieval | Korea |  | 14,786 / 2,953 |
| Longswordsman | Medieval |  | Longswordsman-Mediterranean | 27,918 / 4,425 |
| Samurai | Medieval | Japan |  | 34,944 / 4,461 |
| Berserker | Medieval | Denmark |  | 27,231 / 4,359 |
| Galleass | Medieval |  |  | 17,216 / 3,024 |
| Musketman | Renaissance |  | Musketman-Mediterranean | 29,205 / 4,380 |
| Musketeer | Renaissance | France |  | 31,167 / 4,401 |
| Janissary | Renaissance | The Ottomans |  | 21,819 / 4,476 |
| Minuteman | Renaissance | America |  | 24,987 / 4,413 |
| Tercio | Renaissance | Spain |  | 36,414 / 4,488 |
| Lancer | Renaissance |  | Lancer-Mediterranean | 29,274 / 4,464 |
| Sipahi | Renaissance | The Ottomans |  | 25,052 / 4,444 |
| Hakkapeliitta | Renaissance | Sweden |  | 22,636 / 4,400 |
| Cannon | Renaissance |  |  | 16,807 / 2,932 |
| [Caravel](units/naval/Caravel.md), Blender | Renaissance |  |  | 10,528 / 2,157 |
| Turtle Ship | Renaissance | Korea |  | 5,812 / 3,060 |
| Privateer | Renaissance |  |  | 21,437 / 3,022 |
| Sea Beggar | Renaissance | The Netherlands |  | 16,526 / 3,028 |
| [Frigate](units/naval/Frigate.md), Blender | Renaissance |  |  | 22,214 / 3,699 |
| Ship of the Line | Renaissance | England |  | 24,753 / 3,032 |
| Gatling Gun | Industrial |  |  | 15,180 / 2,939 |
| Rifleman | Industrial |  | Rifleman-Mediterranean | 26,433 / 4,380 |
| Norwegian Ski Infantry | Industrial | Denmark |  | 26,025 / 4,404 |
| Carolean | Industrial | Sweden |  | 31,158 / 4,392 |
| Mehal Sefari | Industrial | Ethiopia |  | 25,545 / 4,446 |
| Cavalry | Industrial |  | Cavalry-Mediterranean | 23,678 / 4,384 |
| Cossack | Industrial | Russia |  | 24,772 / 4,406 |
| Hussar | Industrial | Austria |  | 25,898 / 4,390 |
| Artillery | Industrial |  |  | 24,454 / 2,938 |
| Ironclad | Industrial |  |  | 13,129 / 3,031 |
| Great War Infantry | Modern |  | Great War Infantry-Mediterranean | 35,442 / 4,404 |
| Foreign Legion | Modern | France |  | 30,630 / 4,377 |
| Triplane | Modern |  |  | 3,560 / 3,000 |
| Great War Bomber | Modern |  |  | 6,123 / 2,999 |
| Infantry | Modern |  |  | 34,041 / 4,431 |
| Machine Gun | Modern |  |  | 22,725 / 2,936 |
| Anti-Aircraft Gun | Modern |  |  | 23,489 / 2,939 |
| Landship | Modern |  |  | 1,736 / 1,736 |
| Submarine | Modern |  |  | 6,758 / 1,295 |
| Carrier | Modern |  |  | 15,238 / 2,526 |
| Battleship | Modern |  |  | 16,314 / 2,882 |
| Destroyer | Modern |  |  | 9,343 / 1,813 |
| Marine | Atomic |  |  | 35,049 / 4,431 |
| Fighter | Atomic |  | Fighter-Mediterranean | 4,974 / 3,000 |
| Zero | Atomic | Japan |  | 5,229 / 2,999 |
| Bomber | Atomic |  |  | 7,254 / 3,000 |
| B17 | Atomic | America |  | 9,661 / 2,998 |
| Paratrooper | Atomic |  |  | 31,617 / 4,419 |
| Tank | Atomic |  |  | 27,703 / 4,500 |
| Panzer | Atomic | Germany |  | 30,488 / 4,500 |
| Anti-Tank Gun | Atomic |  |  | 22,039 / 2,928 |
| Atomic Bomb | Atomic |  |  | 9,120 / 2,999 |
| Rocket Artillery | Atomic |  |  | 26,488 / 4,500 |
| Mobile SAM | Atomic |  |  | 24,407 / 4,500 |
| Helicopter Gunship | Atomic |  |  | 8,501 / 2,999 |
| Guided Missile | Information |  |  | 1,105 / 1,105 |
| Nuclear Missile | Information |  |  | 2,388 / 2,388 |
| Mechanized Infantry | Information |  |  | 15,556 / 2,584 |
| Modern Armor | Information |  | Modern Armor-Mediterranean | 25,950 / 4,500 |
| Jet Fighter | Information |  |  | 4,005 / 2,999 |
| Giant Death Robot | Information |  |  | 11,007 / 3,000 |
| Stealth Bomber | Information |  |  | 3,742 / 2,999 |
| SS Booster | Information |  |  | 15,310 / 2,999 |
| SS Cockpit | Information |  |  | 15,215 / 3,000 |
| SS Engine | Information |  |  | 15,241 / 3,000 |
| SS Stasis Chamber | Information |  |  | 15,389 / 3,000 |
| Nuclear Submarine | Information |  |  | 7,148 / 1,430 |
| Missile Cruiser | Information |  |  | 9,188 / 1,841 |

Counted by `ModelCounter` (among the tests).

## Films

Each in the game, closest view through the camera's lens (`lens 2`): Warrior [walk](screenshots/unit-models/gif/Warrior-walk.gif) [fight](screenshots/unit-models/gif/Warrior-fight.gif); Settler [walk](screenshots/unit-models/gif/Settler-walk.gif); Worker [walk](screenshots/unit-models/gif/Worker-walk.gif); Scout [walk](screenshots/unit-models/gif/Scout-walk.gif); Archer [walk](screenshots/unit-models/gif/Archer-walk.gif) [fight](screenshots/unit-models/gif/Archer-fight.gif); Spearman [walk](screenshots/unit-models/gif/Spearman-walk.gif) [fight](screenshots/unit-models/gif/Spearman-fight.gif); Swordsman [walk](screenshots/unit-models/gif/Swordsman-walk.gif) [fight](screenshots/unit-models/gif/Swordsman-fight.gif); Horseman [walk](screenshots/unit-models/gif/Horseman-walk.gif) [fight](screenshots/unit-models/gif/Horseman-fight.gif); Catapult [walk](screenshots/unit-models/gif/Catapult-walk.gif); Trireme [walk](screenshots/unit-models/gif/Trireme-walk.gif) [fight](screenshots/unit-models/gif/Trireme-fight.gif). The losses of each side can be seen falling in the fights.

Turned all the way round, drawn without the game and without the patterns of materials: [Warrior](screenshots/unit-models/gif/Warrior-turntable.gif), [Settler](screenshots/unit-models/gif/Settler-turntable.gif), [Worker](screenshots/unit-models/gif/Worker-turntable.gif), [Scout](screenshots/unit-models/gif/Scout-turntable.gif), [Archer](screenshots/unit-models/gif/Archer-turntable.gif), [Spearman](screenshots/unit-models/gif/Spearman-turntable.gif), [Swordsman](screenshots/unit-models/gif/Swordsman-turntable.gif), [Horseman](screenshots/unit-models/gif/Horseman-turntable.gif), [Catapult](screenshots/unit-models/gif/Catapult-turntable.gif), [Trireme](screenshots/unit-models/gif/Trireme-turntable.gif)

[Dying, and the catapult's shot](screenshots/unit-models/after/dying.jpg), by the same program.
