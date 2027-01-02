# Tank, America: Medium Tank M4A3(75)W Sherman

Reference sheet for the Blender model. Pictures lie outside the repository in `/root/refs/m4/` (author and licence in the `.json` beside each).

**Variant: M4A3(75)W**, large-hatch welded hull, 47° one-piece glacis, rounded cast nose, VVSS, 75 mm M3 in mount M34A1, D78461 turret. Why this one and not the M4A1:
- A true M4A3(75)W stands in the open in Strasbourg ("Cherbourg") and is photographed almost square-on from the left, the right and the front. No other 75 mm Sherman found has that. A second one, in Bastogne, is the same type and has 32 pictures on Commons (category "Tank Sherman (Bastogne)").
- It was an American tank (US Army; only a few to France), fought in 1944-45, and has the plain wedge silhouette everyone knows. The M4A1's cast hull is all compound curves, and no square-on views of it were found.

How sure each line is: **[S]** published source. **[M]** measured here in a photograph (method below). **(g)** general knowledge, not confirmed by a source. Web sources other than Wikipedia were read as search extracts, not as opened pages, because their hosts are closed from here.

## 1. Dimensions

| What | Metres | Source |
|---|---|---|
| Length, with sandshields, gun forward or back | 6.27 (247 in). The gun does not reach beyond the hull | [S1] |
| Length, without sandshields | 5.89 (232 in, M4A3 75 mid production); 5.80 [M] from sprocket track to rear lip | [S2] |
| Width without / with sandshields | 2.616 (103 in, M4A1 sheet) / 2.667 (105 in) | [S3], [S1] |
| Height over commander's cupola | 2.94 (115.7 in) | [S1] |
| Height over turret hatch, early type without cupola | 2.74 (108 in) | [S3], [S4] |
| Ground to top edge of hull side | 1.87 [M], same in both side views | P1, P5 |
| Ground to top of turret roof | about 2.65 [M], corrected for distance | P1 |
| Fire height (bore axis) | 2.235 (88 in) | [S1] |
| Ground clearance | 0.432 (17 in) | [S1] |
| Turret ring, inside | 1.753 (69 in) | [S1] |
| Track centre to centre (tread) | 2.108 (83 in); so 2.53 over the tracks | [S1] |
| Track width / pitch / links a side | 0.4206 (16.56 in) / 0.1524 (6 in) / 79 | [S1] |
| Ground contact | 3.734 (147 in) | [S1] |
| Road wheel | 0.508 x 0.229 (20 x 9 in), 2 a bogie, 3 bogies a side | [S3] |
| Idler, at the rear, adjustable | 0.559 x 0.229 (22 x 9 in) | [S1] |
| Sprocket, at the front | 13 teeth, pitch diameter 0.636 (25.038 in) | [S1] |
| Return rollers | 3 a side, one on an arm behind each bogie; 0.20 diameter [M] | [S1], P5 |
| Gun, 75 mm M3 | bore 0.075; tube 2.81 (rifling 96.2 + chamber 14.4 in) | [S5] |
| Barrel from rotor shield to muzzle | about 1.75 [M], outside 0.12 at the muzzle, 0.19 at the root | P3 |
| Turret, without gun | about 2.15 long, 2.4 with rotor shield; 1.85 to 1.9 wide; 0.70 high without cupola [M, ±0.1] | P1, P3 |

### Running gear, seen from the side
z = 0 at the axle of the first (front) road wheel, positive to the rear; y = 0 on the ground.

| Part | z | y of axle | Note |
|---|---|---|---|
| Sprocket | -0.48 | 0.73 | |
| Road wheels 1 to 6 | 0, 0.83, 1.46, 2.29, 2.91, 3.73 | 0.31 | wheels of a bogie 0.83 apart, next bogie's wheel 0.63 on |
| Bogie brackets (centre) | 0.42, 1.87, 3.33 | top of box 0.85, bottom 0.35 | 1.455 apart; box 0.50 wide above, 0.23 below |
| Return rollers | each 0.40 behind its bracket | 0.90 | arm rises to the rear |
| Idler | 4.37 | 0.74 | sprocket to idler 4.84 |
| Turret centre | 1.98 | | a little behind the middle of the ground contact (1.87) |

Method: `Tank Sherman Cherbourg ... 1.jpg` at 1280 px. Axles at x = 224, 395, 517.5, 683, 800.5, 958 (y 708), sprocket (126, 630), idler (1077, 627), ground y 770. 734 px between first and last wheel = 147 in, so **4.99 px an inch, 196.6 px a metre**. `photo1` from the other side: axles x = 1023.5 to 292.5, sprocket (1112, 583), idler (164, 598), 4.97 px an inch. Both give the same bogie spacing (57.4 and 57.3 in) and sprocket to idler (190.6 and 190.7 in). Check: the belt length from these numbers plus normal sag is about 473 in, and 79 links x 6 in are 474. The table takes the mean of both.

### Hull
| Plate | Value | Source |
|---|---|---|
| Glacis | 47° from the vertical, 64 mm | [S1], [W1]; 47.6° [M] in P1 |
| Glacis foot / top edge | z = -0.29 / +0.48; y = 1.20 / 1.87 | [M] |
| Sponson sides | vertical, 38 mm, lower lip at y = 1.17; 0.69 high in front | [W1], [M] |
| Top edge of the side | level from the glacis to about z = 1.9, then falling 7° to y = 1.47 at the rear | [M] P1 |
| Hull rear end | side plate ends at z = 4.8, lip with exhaust opening at 4.97 | [M] |
| Rear plates | 38 mm, 0 to 22° depending on plate | [S1] |
| Nose (differential cover) | one casting, rounded, 51 to 108 mm, bolted to the glacis along a flange with a row of bolts | [W1], P3 |
| Turret armour | front 76 mm, sides 51 mm, all cast, no flat faces | [S6] |

## 2. Parts a viewer would miss
Sizes without a source are [M] from the pictures or (g).

**Turret, top to bottom**
- Commander's cupola, right rear of the roof: ring of six glass vision blocks, split or single lid with periscope, about 0.8 across (g). Left of it the loader's small oval hatch (only on later D78461 turrets), else none. New Orleans shows the older split hatch ring: do not copy that.
- .50 cal M2HB on a pintle behind the hatch, barrel up or to the rear, with ammunition box (P6, P7); its travel clamp on the turret rear.
- Gunner's periscope in an armoured hood in front of the commander ([S7]); vane sight; two small lifting eyes in front; mushroom ventilator; aerial base on the left rear of the bustle with a rod of 2 to 3 m.
- Pistol port: a raised rectangular door with a hinge on the left side (P3, P5).
- Rotor shield M34A1: full-width half cylinder, with a sight hole on its right and the coaxial .30 on its left, lifting rings on top, and a stepped box where the barrel enters with bolts on top (P1, P4, P6).
- Rough cast skin, a foundry mark and part number raised on the cheek beside the gun (P1), flat bustle with two lifting eyes.

**Hull front**
- Bow .30 Browning in a ball inside a raised oval ring with a rod for the cover, on the tank's right (left in a picture from the front); round bulged antenna base beside it on older hulls.
- Two large hatches for driver and assistant, each with a rotating periscope, lids swing outward.
- Gun travel lock: an A-frame fork hinged in the middle of the glacis, lying down or holding the barrel (P3, P6, P8).
- Headlights and small blackout markers inside hoops of flat bar, one each side; siren inside or beside the left guard; plug holders for the lamps beside them.
- Weld beads along every plate edge, 10 to 15 mm wide, visible from five metres.
- Two pairs of towing lugs with clevis shackles low on the nose; 13 or so bolts along the flange.
- Front mudguards: rounded sheet caps over the sprockets.

**Sides**
- Sponson lip with holes for sandshields every 0.25 m (P1, P2). Lifting rings: two in front, two on the rear deck.
- Racks of spare grousers as a row of slanted rods on some tanks (P6).
- Running gear: bracket with four vertical ribs and raised casting letters, two scissor arms with slots, bolts below, a flat C-shaped steel strip as return skid on top, volute springs visible inside from behind (P9, P4).
- Two kinds of road wheel, both true, also mixed on one tank (P1, P5): pressed dish with six shallow spokes, and open five-spoke casting. Two kinds of sprocket: full disc (P1) and plate with deep scallops (P5). Choose one for the whole tank; disc plus dished wheel reads cleanest.
- Tracks: double-pin link, outer and inner connector with a guide tooth (long flat-topped fang) between every two shoes; shoe either rubber block with chevron (T48) or steel chevron (T54E1). Teeth stand up inside on the lower run and hang down on the upper run.

**Rear deck and back**
- Ford V8 deck: two big grille doors with fine bars running fore and aft, splash guard ring behind the turret, round armoured filler caps left and right, two lifting rings, tail light guards at the corners.
- Pioneer tools: shovel, axe, mattock, crowbar, sledgehammer, track wrench in clamps on the deck; tow cable along the left side (g for the exact places; sledgehammer and idler wrench behind the grille doors on the sister M4A3(76)W, [S8]).
- Rear plate: folding stowage rack, holders for spare track links ([S9]), exhaust deflector with louvres between the sponsons, towing pintle and two lugs, doors to the engine.
- Crew stowage in the field: rolled tarpaulin, packs and bedrolls on the turret rear, wooden ration crates on the deck (P6), logs or sandbags, spare links on the glacis. One roll, two packs, a crate and a coil of cable are enough.

## 3. Paint and markings
- Olive drab No. 9, lusterless. Closest modern chip FS 33070: sRGB 84 79 61, reflectance 8 % [S10], so **linear 0.089 0.078 0.047**. That is the base colour of the fresh paint. Another paint maker gives #3e4022 (linear 0.048 0.051 0.016); so the hue is not certain, the darkness is.
- Star: plain white, five points, one point up on glacis, to the rear on the deck ([W2]). Sizes for a Sherman: turret sides 20 in (0.51 m), glacis 25 in (0.64 m), engine deck 60 in (1.52 m), there often with a circle broken at the points ([W2]). Crews often dulled, painted over or ringed the stars because gunners aimed at them ([W2]): muddy them, do not leave them clean.
- Bumper code on the nose casting, white, at most 4 in (0.10 m) high: division and regiment or battalion on the tank's right, company and vehicle number on its left ([W2]). Real example P6, P8: `2△67△-I` and `D-32` (2nd Armored Division, 67th Armored Regiment). The triangle stands for armor.
- **Suggested for our tank**, from the M4A3(75)W in Bastogne: company B, 41st Tank Battalion, 11th Armored Division ([S11]): `11△41△` and `B-12` (number of the vehicle free). Registration `USA 3081532`, ordnance number 48935 ([S7]).
- Registration number on the hull sides towards the rear, digits up to 4 in, "U.S.A." above or before it, ordered in blue drab in 1942, white from 1943 ([W2]).
- Name on the sponson side in white capitals about 0.10 m high ("DRAFTEE", P6), usually beginning with the company's letter. For company B: invent one, for instance "BRAVADO".
- Yellow bridge-class disc is British practice; US tanks seldom had it in the field.

## 4. Movement, for the animation
- Speed: 42 km/h (26 mph) on roads [S11], 34 km/h held for long (21 mph, mid production [S2]). In the country 15 to 25 km/h (g). Turning circle 18.9 m (62 ft), climbs 0.61 m, crosses 2.29 m [S1].
- Suspension: each bogie is a pair of arms that rock against two upright volute springs in the bracket. When one wheel rises, its arm presses the spring seat and the other wheel is pushed down: the wheels of one bogie move **against each other**, the three bogies independently. Travel is short, about 0.10 m at a wheel (g). So: many small quick nods, no floating. The upper run sags between the rollers and slaps, one link behind the other.
- Hull: squats about 1° at the rear on starting, dips 1.5 to 2° on braking with one rebound; on firing rocks back about 1° and settles in half a second (g).
- Gun recoil 0.305 m (12 in) [S12]: back in under 0.1 s, out again in about 0.4 s (g). Short orange flash, then a grey-white ball, and dust knocked up from the ground in front of the hull (g).
- Rate of fire 20 rounds a minute at most [S13]; 6 to 8 s between aimed shots reads right (g).
- Turret: 360° in 15 s, **24° a second**, hydraulic [S1]. Elevation +25°, depression -12° [S1] or -10° [S4].
- The gun is gyro-stabilised in height only ([W1]): while driving the barrel holds its angle a little while the hull nods. A telling detail.
- Exhaust: low at the rear between the sponsons through the deflector; a puff of blue-grey on starting, then hardly any (petrol engine) (g). Dust: two fans from the tracks, higher behind the rear.
- Crew of 5. Commander chest-high in the cupola, one hand on the lid; driver (left) and assistant with heads out on the march; all lids shut in a fight. Dress (g): M1938 helmet of brown fibre and leather with ear flaps and goggles on the forehead, short tan "tanker" jacket with knitted collar, or olive coveralls, throat microphone.
- Burning: in the British count in Normandy 33 of 40 knocked-out Shermans had burned, after 1.89 hits on average; wet stowage, which our variant has, brought this to about 15 % ([W1]). The sequence (g): hit flash, smoke from the hatches within seconds, then a roaring upright flame like a blow-torch from the turret hatches, for a minute or more, thick black smoke afterwards for hours.
- Wreck poses (g): standing level with lids open, barrel drooping, rubber burnt off so that it stands lower on that side; one track thrown and lying out in front; after an ammunition explosion the turret shifted or off. Paint burnt to pale grey-pink and rust around the hatches.

## 5. Colours measured
With `pictures.py measure`; linear RGB, median (p10 to p90 of green). Photographs give hue and spread, not true brightness: brightness comes from section 3.

| What | Picture | Linear RGB | Green p10 to p90 |
|---|---|---|---|
| Side plate in open shade (modern gloss green, greener than wartime) | P1 | 0.077 0.096 0.072 | 0.064 to 0.126 |
| Turret cheek under open sky, same paint | P1 | 0.396 0.465 0.341 | 0.407 to 0.691 |
| Bogie bracket in shade | P1 | 0.037 0.046 0.033 | 0.008 to 0.073 |
| Lusterless olive, lit by flash | P9 | 0.361 0.344 0.269 | 0.282 to 0.421 |
| Rubber tyre, worn tread, flash | P9 | 0.395 0.385 0.393 | 0.152 to 0.438 |
| Track connector, steel under old paint, flash | P9 | 0.233 0.245 0.321 | 0.117 to 0.468 |

What to take from it: olive is **1.05 : 1 : 0.78**, so a little to the warm side, never grass green. Roof to shaded side differ by about 5 times: bake the occlusion under the sponsons dark. For albedo: paint 0.089 0.078 0.047, dusty upper faces mixed up to 0.16 0.14 0.10 (g), rubber 0.03 to 0.05 and nearly neutral (g), bare track steel on the running faces metal at 0.35 to 0.45, elsewhere brown rust and mud (g). No picture with wartime dust could be measured.

## 6. Pictures
All in `/root/refs/m4/`. Views are named as seen by the crew ("left" is the driver's side).

| No. | File, page, author, licence | View | What it teaches |
|---|---|---|---|
| P1 | `Char_Cherbourg_Tank_Cherbourg_Strasbourg_photo1.jpg`: [Char Cherbourg - Tank Cherbourg - Strasbourg photo1.jpg](https://commons.wikimedia.org/wiki/File:Char_Cherbourg_-_Tank_Cherbourg_-_Strasbourg_photo1.jpg), Sami Mlouhi, CC BY-SA 4.0 | right side, square-on; turret turned to the camera | The elevation to match in Blender: glacis angle, falling deck, bogies, disc sprocket on this side, turret from the front with rotor shield, sight hole, lifting rings. Measured |
| P2 | `Char_Cherbourg_Tank_Cherbourg_Strasbourg_photo3.jpg`: [Char Cherbourg - Tank Cherbourg - Strasbourg photo3.jpg](https://commons.wikimedia.org/wiki/File:Char_Cherbourg_-_Tank_Cherbourg_-_Strasbourg_photo3.jpg), Sami Mlouhi, CC BY-SA 4.0 | left side, slightly from the front | Scalloped sprocket on this side, headlight guards in profile, turret from the rear. French markings: leave out |
| P3 | `Char_Cherbourg_Tank_Cherbourg_Strasbourg_photo2.jpg`: [Char Cherbourg - Tank Cherbourg - Strasbourg photo2.jpg](https://commons.wikimedia.org/wiki/File:Char_Cherbourg_-_Tank_Cherbourg_-_Strasbourg_photo2.jpg), Sami Mlouhi, CC BY-SA 4.0 | front, square-on, low | Nose casting, flange bolts, towing lugs, bow gun ring, headlight guards, travel lock, track width and steel chevron shoes, turret and barrel in profile, pistol port |
| P4 | `Tanque_II_2504363585_.jpg`: [Tanque II (2504363585).jpg](https://commons.wikimedia.org/wiki/File:Tanque_II_(2504363585).jpg), Jorge Bueno, CC BY-SA 2.0 | right, three-quarter rear, close | Idler with tensioning hub, bogies from behind with the volute springs visible, return rollers, connectors and guide teeth, sponson lip, track rack at the rear, barrel with the step at the shield. Best picture for tracks |
| P5 | `Tank_Sherman_Cherbourg_au_port_du_Rhin_de_Strasbourg_1.jpg`: [Tank Sherman Cherbourg au port du Rhin de Strasbourg 1.jpg](https://commons.wikimedia.org/wiki/File:Tank_Sherman_Cherbourg_au_port_du_Rhin_de_Strasbourg_1.jpg), Tangopaso, Public domain | left side, square-on, even light | The second elevation and the sharpest for the running gear; both kinds of road wheel; turret rear with pistol port and lifting eyes. Measured |
| P6 | `M4A3_tank_at_the_National_World_War_II_Museum_in_New_Orleans.jpg`: [M4A3 tank at the National World War II Museum in New Orleans.jpg](https://commons.wikimedia.org/wiki/File:M4A3_tank_at_the_National_World_War_II_Museum_in_New_Orleans.jpg), Lynn F, CC BY 2.0 | left, three-quarter front | **Older hull (small hatches, steeper glacis, welded-on plates): do not copy the hull.** Good for turret M34A1, travel lock holding the barrel, headlights, .50 cal, star, name, code, crates, rubber track, mudguards |
| P7 | `M4A3_tank_at_the_National_World_War_II_Museum_New_Orleans.jpg`: [M4A3 tank at the National World War II Museum, New Orleans.jpg](https://commons.wikimedia.org/wiki/File:M4A3_tank_at_the_National_World_War_II_Museum,_New_Orleans.jpg), Lynn F, CC BY 2.0 | same, wider | Same tank; size beside a man, lid and machine gun against the light |
| P8 | `M4A3_tank_in_the_National_World_War_II_Museum_New_Orleans.jpg`: [M4A3 tank in the National World War II Museum, New Orleans.jpg](https://commons.wikimedia.org/wiki/File:M4A3_tank_in_the_National_World_War_II_Museum,_New_Orleans.jpg), Lynn F, CC BY 2.0 | front, turret turned to its right | Same tank; code `2△67△-I` and `D-32` on the nose, raised casting numbers, travel lock folded, star on the cheek, pack on the turret rear |
| P9 | `M4_Sherman_VVS_Mid_bogie_DSC_0977_13420293065_.jpg`: [M4 Sherman VVS Mid bogie DSC 0977 (13420293065).jpg](https://commons.wikimedia.org/wiki/File:M4_Sherman_VVS_Mid_bogie_DSC_0977_(13420293065).jpg), Bill Abbott, CC BY-SA 2.0 | running gear close, left side seen from outside | The bogie in all its parts: bracket ribs, casting letters, skid strip, arms, slots, axle caps, spring seat, roller arm, pressed wheels, connectors, guide teeth, smooth shoes |

### What is still missing
Commons refused nearly everything after the first pictures (again and again "wait 600 seconds"), so there are 9 pictures, not 15. Not covered by any of them: **straight rear, view from above, engine deck, turret roof and hatches, tools on the deck, in motion, firing, burning, knocked out, crew**. What sections 2 and 4 say about those is (g) unless a source stands beside it.

To fetch next, in this order (`pictures.py get "File:<title>" /root/refs/m4 1280`); titles come from the Commons categories, none of these was looked at:
- Tank Sherman (Bastogne) foto 2.JPG, and foto 1, 3, 4: the same variant from other sides
- M4 Sherman VVS drive return DSC 0975 (13420412743).jpg and M4 Sherman VVS drive return closer DSC 0976 (13420413673).jpg: sprocket or roller close
- M4 Turret Stbd Aft DSC 0006 (11794455884).jpg, M4 Turret Trainer Port Aft DSC 0007 (11794283293).jpg, M4TurretTrainerSbdForeDSC 0002 (11794798066).jpg: turret
- M4 burning leipzig.jpg: burning
- SC 337272 - The "Baby Kenneth VI", a Ninth U.S. Army General Sherman tank, which was hit four times by a German 88-mm shells in action at Hottorf, near Erkelenz, Germany. (52203979011).jpg: knocked out
- Tanks are shown reducing an enemy position.jpg: firing
- Tank crew standing in front of an M-4 tank, Ft. Knox1a35215v.jpg: wartime colour photograph of crew and paint
- M4A3 Sherman medium tank - Collings Foundation - Massachusetts - DSC07120-001.jpg
- At Museum of American Armor 2024 055.jpg: hatches
- SC 196110-S- T 4 Claude Mann, Chicago, ILL, is the driver of an M-4 tank attached to a motor transport unit, near Nacy, France. 5 November, 1944. (52009374239).jpg: driver in his hatch
- Tank Sherman Cherbourg au port du Rhin de Strasbourg 2.jpg and Tanque III (2504363029).jpg
- M4A2suspension.png: drawing of the suspension
- TM 9-731B Medium Tank M4A2 (1943).djvu: the manual; the tool gives only its first page

## 7. Sources
- [S1] M4A3(75)W late production data sheet, theshermantank.com/wp-content/uploads/M4A3-75w-spec-sheet.pdf
- [S2] M4A3 75 mid production, same site, M4A3-75d-mid.pdf
- [S3] M4A1 mid war, same site, M4A1-74d-mid.pdf
- [S4] afvdatabase.com/usa/m4sherman.html
- [S5] 75 mm gun data, theshermantank.com/wp-content/uploads/M3-gun-Data.pdf
- [S6] historyofwar.org, article on the Medium Tank M4A3
- [S7] the.shadock.free.fr/sherman_minutia, page on Fisher M4A3(75)W
- [S8] search extract on rear deck stowage of the M4A3(76)W HVSS
- [S9] militarytrader.com, "A look at the M4A3 75mm (W) Sherman"
- [S10] e-paint.co.uk and hextoral.com for FS 33070; britmodeller.com for the match to No. 9
- [S11] outono.net and tracesofwar.com on the Bastogne tank; armedconflicts.com for 26 mph
- [S12] search extract on the M34A1 mount, page not certain; also -12.5° to +25° there
- [S13] theshermantank.com, M4 early data sheet
- [W1] Wikipedia, "M4 Sherman". [W2] Wikipedia, "United States military vehicle markings of World War II"; the star sizes from its table, by search extract
