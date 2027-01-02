# Tank, England: Cruiser Tank Mk VIII Cromwell Mk IV (A27M)

Reference sheet for the Blender model. Pictures lie outside the repository in `/root/refs/cromwell/` (author and licence in the `.json` beside each).

**Variant: Cromwell Mk IV**, 75 mm gun, the most numerous mark (over 1,935, [W1]), 14 in tracks, as in Normandy with the 22nd Armoured Brigade, 7th Armoured Division. Models for it: T190003 (Bovington), T183223 (Overloon), "Blenheim" (American Heritage Museum). Mk IV and Mk V look alike from outside except for welding instead of rivets on the hull.

How sure each line is: **[S]** published source. **[M]** measured here in a photograph. **(g)** general knowledge, not confirmed. Web sources other than Wikipedia were read as search extracts, not as opened pages, because their hosts are closed from here.

## 1. Dimensions

| What | Metres | Source |
|---|---|---|
| Hull length | 6.35 | [S1] |
| Length with gun forward | 6.42: the muzzle stands only 0.07 in front of the hull | [S1] |
| Width | 2.91 | [S1] |
| Height | 2.49 | [S1] |
| Ground clearance | 0.41 | [S1] |
| Turret ring | 1.524 (60 in) at the balls, about 1.45 (57 in) free | [S2], [S3] |
| Ground contact | 3.734 | [S4], [S5] |
| Track | 0.356 (14 in) wide, pitch 0.102 (4 in), 124 to 126 links a side (sources differ), dry single pins, skeleton links of manganese steel | [S4], [S6], [S7] |
| Later track | 0.394 (15.5 in), sprocket then with 18 teeth; not for our tank | [S6], [S8] |
| Sprocket, at the rear | 20 teeth (counted in C3 and C5, agrees with [S8]); pitch diameter 0.650 (from 20 x 4 in); 0.72 over the teeth [M] | |
| Road wheels | 5 a side, double, rubber tyred; diameter **0.79 [M]**. Published only for the Crusader of the same family: 32 in (0.81) | C3, [S9] |
| Idler, at the front | about 0.53 [M, ±0.05], spoked disc | C7 |
| Return rollers | none: the belt lies on the road wheels | [W1] |
| Gun, QF 75 mm Mk V | bore 0.075; barrel 2.74, whole gun 2.86; single-baffle muzzle brake | [S10] |
| Turret | about 2.3 long, 1.75 wide, 0.75 to 0.80 high without cupola [M, ±0.15] | C5, C4 |

### Running gear, seen from the side
z = 0 at the axle of the first (front) road wheel, positive to the rear; y = 0 on the ground.

| Part | z | y of axle |
|---|---|---|
| Idler | -0.79 [M, ±0.08] | 0.74 [M, ±0.06] |
| Road wheels 1 to 5 | 0, 0.93, 1.87, 2.80, 3.73 (ground contact divided by 4; equal spacing agrees with C3 within the error of measuring) | 0.45 |
| Sprocket | 4.55 [M] | 0.64 [M, ±0.06] |

Gap between neighbouring wheels 0.14. Outer and inner wheel of a pair leave a slot of about 0.10 (g) for the guide teeth, which stand in the middle of every link.

Method for the wheels: C3 at 1280 px. Left and right edges of the five outer tyres at x = 500 to 697, 720 to 862, 894 to 1000, 1017 to 1107, 1115 to 1182 were fitted with one perspective line, the spacing being equal. Diameter = 0.847 of the spacing, remaining error 3 px on average. The sprocket (x 368, edges 252 and 493) then lies 0.82 behind the last wheel. Check: a belt round these wheels is about 12.7 m long; 126 links x 4 in are 12.8.

### Armour and angles
| Plate | Value | Source |
|---|---|---|
| Driver's plate (upright, with visor and Besa) | 64 mm [W1], upright | C4 |
| Glacis between it and the nose | 30 mm, 23° above the horizontal (67° from the vertical) | [S1] reads "glacis 30 mm at 23°" |
| Nose plate | 57 mm [S1], leaning back at its foot, by eye about 20° (g) | C1, C6 |
| Hull sides | 32 mm, upright | [S1] |
| Hull rear | 32 mm, upright and flat | [S1], [W1] |
| Turret | front 76, sides 63, rear 57, roof 20 mm; all walls upright | [S1] |

## 2. Parts a viewer would miss
**Turret, top to bottom**
- Box with six walls seen from above: flat front, two long sides, two slanting rear corners, flat rear. Edges sharp, skin slightly pitted as rolled.
- **Big conical bolts** hold the outer armour: domed cone about 0.10 across on a round washer. On the front 5: three on the right half, two on the left (C4, C6). On each long side two rows of 4 to 5, the lower row just above the roof of the hull, and a few on the rear corners (C2, C5, C8). Count them in the pictures; this is what makes the tank recognisable.
- Opening in the front for the gun: a rectangle with rounded corners about 0.55 wide and 0.45 high, the mantlet lies **behind** it, dark inside, with barrel and coaxial Besa (in a stepped box to the left of the gun as the crew sees it) coming out (C2, C4).
- Lifting eyes: two in front corners, two at the rear, each on a bolted block. Round pistol port (a domed disc with six bolts) on the rear corner of each side (C5, C3).
- Commander's cupola on the **left rear** of the roof (C7): low ring with two lids that stand open like ears, episcopes, blade sight. Loader's hatch on the right, further forward, its lid open in C7; domed ventilator in the front half of the roof; two periscopes; two aerials at the rear; spotlight on the left side on a bracket (C2); AA machine gun mount seldom used.
- A flat splash strip along the foot of the sides; smoke-bomb thrower opening in the roof (g).

**Hull front**
- Driver on the right: thick round visor, hinged at the side, two bolts and a small gate (C4, C6). Hull gunner on the left: Besa 7.92 mm in a big round bolted ring of 8 bolts (C4).
- Domed ventilator between them on top; driver's periscopes; on the F hull a side door for each man swung open at the shoulder (C2).
- Glacis with rows of countersunk bolts; two headlamps each inside two thin hoops (C1, C4, C7); two lugs with shackles on the nose and two big shackles at the sides; width-marker rods with a white ball.
- Mudguards: wide, rounded or chamfered, drawn far down in front of the idler (C1 rounded, C6 chamfered). Ribs pressed into the long side flaps.

**Sides and rear**
- Long stowage bins on the track guards beside the turret with pressed ribs and clasps (C2, C8); tow cable along their foot in brackets; serial number on them.
- Air intakes on both sides of the engine deck under an armoured lip (C3); deck of bolted flat plates with lifting eyes; raised exhaust outlet across the rear with a mesh; on top of it, from August 1944 on, the curved **sheet cowl** that throws the smoke backwards ([S11]; [W1]).
- Flat rear plate with two rows of bolts, smoke-generator brackets, towing hitch, telephone box, rear lamps, square convoy plate. Steps in the rear mudguards (C3).
- Wheel: dished disc, rim flange, **8 nuts** on a ring, three holes, domed hub cap (C8); tyres of the early sort are pierced all round (C7). Sprocket: toothed ring bolted to a dish with oval holes, 8 nuts at the hub (C3).
- Track link: two ribs across, hollow between them, one tall guide tooth in the middle, pin heads outside (C1, C8).
- In the field: camouflage net over turret and bins (C1, C3), packs, folded tarpaulin, tins, ammunition boxes, steel helmets with nets hung on the turret bolts (C2, C8). For landing: tall sheet wading trunks at the rear (C10).

## 3. Paint and markings
- SCC No. 15 olive drab, ordered in April 1944 ([S12]). No official modern value exists. Paint makers give sRGB #353b19, #535041, #434029, #52543f ([S13]); their mean is about **linear 0.066 0.066 0.034**, reflectance 4 to 8 %. It is a little greener than the American olive: about 1 : 1 : 0.5 against 1.14 : 1 : 0.6.
- British tanks seldom had stars on front or sides, normally one on the turret rear, and a large one in a circle on roof or engine deck for aircraft ([W2]).
- **Serial**: letter T and six digits, white, sides of the bins and front and rear plate (C1 `T190003`, C5 `T183223`, C10 `T121766W` on a 4th CLY tank on 7 June 1944). W at the end means welded ([W1]). A Mk IV of the right series: T187888 existed ([S14]); use an invented neighbour, for instance `T187862`.
- **Division**: red jerboa facing right on a white disc on a red square, 1944 to the end of the war ([S15]). About 9 in (0.23 m) ([W2]).
- **Arm of service**: 9 in square, red for the armoured brigade, white number 51, 52 or 53 for its regiments ([S16]); C6 shows 51 on red. The reconnaissance regiment, 8th Hussars, carried 45 on a square of green and blue, as in C4 and C1 (those two tanks wear other divisions' signs).
- Places: division sign on the left of nose and rear plate, arm of service on the right, as the crew sees it ([W2], [S16]). Bridge class: yellow ring with `26` (C4, C6).
- **Squadron**: outline in the regiment's colour, red for the senior regiment, yellow for the second, blue for the junior; A triangle, B square, C circle, headquarters diamond; 8 to 12 in high, on the turret sides ([W2]). The number of the troop may stand in it (C5: 3 in a circle).
- Names in white on the glacis or the bins ("BLENHEIM", C4). Reports on the 4th CLY differ: some tanks had nothing but serial and name ([S16]).
- **Suggested for our tank**: 1st Royal Tank Regiment, red square with 51 and jerboa on the nose, B squadron's red square on the turret, `T187862`, name with a B, for instance "BARNSLEY".

## 4. Movement, for the animation
- Speed 64 km/h (40 mph) as built, later geared down to 51 km/h (32 mph) ([W1]); in the country 29 km/h ([S5]). The fastest British tank of the war: three of them jumped a 6 m canal ([W1]). Steers with both tracks driven, so it takes bends in a sweep without stopping; can turn on the spot (g).
- Suspension: every wheel on its own trailing arm with a long coil spring lying slanted inside the hull side, dampers on four of five ([W1]). Each wheel rises and falls **alone**, by about 0.20 to 0.25 m (g; no figure for the Cromwell found, other Christie tanks have 0.28 to 0.36). The belt's upper run rides on the wheel tops and follows them in waves.
- Hull: long soft pitching, about one swing a second: rises 2° at the nose on starting, dives 3° on braking and swings twice; on firing rocks back 1.5° and returns slowly (g). Beside it the Sherman nods short and stiff: this contrast tells the two apart even at a small size.
- Recoil length not found; about 0.30 m (g). Flash sideways out of the muzzle brake as two flat jets, dust to both sides (g).
- Rate of fire 9 aimed rounds a minute standing, 7 on the move at 9 to 12 km/h, in Soviet trials ([S14]).
- Turret 360°, hydraulic; speed not published in anything found, take 24° a second as on the Sherman (g). Elevation +20°, depression -12° ([S5]).
- Exhaust upwards at the rear end of the deck; on starting a dense plume that gave the tank away, worst in damp air ([S14], [S11]). With the cowl it rolls out behind, low.
- Crew of 5: commander, gunner, loader in the turret, driver right, hull gunner left. On the march two or three sit or stand out of the turret (C10). Dress: black beret with badge over the left eye, goggles and headset; battledress or green denim one-piece overall; the padded "pixie" suit only from autumn 1944 ([S17]).
- Wrecks (Villers-Bocage, 13 June 1944; the German pictures are listed below): standing in the road with open hatches, gun turned aside, tyres burnt off, one track slack, stowage scattered round it (g).

## 5. Colours measured
With `pictures.py measure`; linear RGB, median (p10 to p90 of green). All museum paint under lamps: hue and spread only.

| What | Picture | Linear RGB | Green p10 to p90 |
|---|---|---|---|
| Turret side, lit softly from above | C1 | 0.165 0.166 0.129 | 0.151 to 0.183 |
| Turret side, turned from the light | C1 | 0.138 0.141 0.105 | 0.133 to 0.149 |
| Turret rear corner under the net | C3 | 0.230 0.229 0.190 | 0.092 to 0.304 |
| Road wheel dish | C3 | 0.276 0.289 0.250 | 0.177 to 0.342 |
| Tyre and its shadow | C1 | 0.105 0.101 0.091 | 0.013 to 0.218 |
| Tyre face, lit | C3 | 0.227 0.228 0.200 | 0.144 to 0.360 |
| Track, rusty, lit | C1 | 0.224 0.169 0.142 | 0.021 to 0.328 |
| Track underside, lit | C3 | 0.191 0.148 0.122 | 0.066 to 0.318 |

What to take from it: paint **0.99 : 1 : 0.77**; track **1.3 : 1 : 0.84**, so red-brown, clearly warmer than the paint; tyre neutral at two thirds of the paint. For albedo: paint 0.066 0.066 0.034, track 0.16 0.12 0.10 in the hollows and bare metal on the ribs (g), tyre 0.04 (g).

## 6. Pictures
All in `/root/refs/cromwell/`. Views are named as the crew sees it.

| No. | File, page, author, licence | View | What it teaches |
|---|---|---|---|
| C1 | `Cromwell_A27M_front_right_2017_Bovington.jpg`: [Cromwell (A27M) front-right 2017 Bovington.jpg](https://commons.wikimedia.org/wiki/File:Cromwell_(A27M)_front-right_2017_Bovington.jpg), Morio, CC BY-SA 4.0 | right, three-quarter front | The whole tank; bolts, muzzle brake, gun opening, headlamp hoops, rounded mudguards, belt and idler, net, serial, colour. Divisional marks are those of a Polish regiment |
| C2 | `Front_left_Cromwell_tank_AHM_2024_04_28.jpg`: [Front left, Cromwell tank, AHM, 2024-04-28.jpg](https://commons.wikimedia.org/wiki/File:Front_left,_Cromwell_tank,_AHM,_2024-04-28.jpg), Joshbaumgartner, CC BY-SA 4.0 | left side of turret and hull front, close | Coaxial Besa in its box, cone bolts and washers, open side door of the hull gunner, bin with ribs and clasps, spotlight, pack and helmet, ammunition boxes |
| C3 | `Cromwell_A27M_rear_right_2017_Bovington.jpg`: [Cromwell (A27M) rear-right 2017 Bovington.jpg](https://commons.wikimedia.org/wiki/File:Cromwell_(A27M)_rear-right_2017_Bovington.jpg), Morio, CC BY-SA 4.0 | right, three-quarter rear | Engine deck, air intake, exhaust mesh, flat rear plate, steps, sprocket (20 teeth counted), all five wheels. Measured |
| C4 | `Front_Cromwell_tank_AHM_2024_04_28.jpg`: [Front, Cromwell tank, AHM, 2024-04-28.jpg](https://commons.wikimedia.org/wiki/File:Front,_Cromwell_tank,_AHM,_2024-04-28.jpg), Joshbaumgartner, CC BY-SA 4.0 | front, square-on | Visor, Besa in its bolted ring, glacis bolts, lamps, shackles, five turret bolts, gun opening, signs 45, 26, squadron and division in their places, 14 in track from the front |
| C5 | `Cromwell_A27M_pic7.jpg`: [Cromwell (A27M) pic7.JPG](https://commons.wikimedia.org/wiki/File:Cromwell_(A27M)_pic7.JPG), AlfvanBeem, CC0 | right side, a little from the rear | Nearest thing to a side view: turret length, pistol port dome, bin with serial, slack belt on the wheel tops, sprocket. **First road wheel, idler and all tyres are missing on this tank** |
| C6 | `Cromwell_A27M_pic2.jpg`: [Cromwell (A27M) pic2.JPG](https://commons.wikimedia.org/wiki/File:Cromwell_(A27M)_pic2.JPG), AlfvanBeem, CC0 | right, three-quarter front | Same tank: closed visor, ball mount, angled mudguards, signs `51` on red, `26`, and the sharpest view of the front bolts |
| C7 | `Puckapunyal_Cromwell_2.jpg`: [Puckapunyal-Cromwell-2.jpg](https://commons.wikimedia.org/wiki/File:Puckapunyal-Cromwell-2.jpg), Bukvoed, CC BY 2.5 | left, three-quarter front | Cromwell Mk I with the longer 6-pounder: take hull, idler, track, lids on the roof, lifting eyes, not the gun and not the pierced tyres |
| C8 | `Right_side_Cromwell_tank_AHM_2024_04_28.jpg`: [Right side, Cromwell tank, AHM, 2024-04-28.jpg](https://commons.wikimedia.org/wiki/File:Right_side,_Cromwell_tank,_AHM,_2024-04-28.jpg), Joshbaumgartner, CC BY-SA 4.0 | right side, close | Wheels with nuts, holes and hubs, double wheel, link by link of the belt, bins with clasps, tow cable, bolts. Best picture for materials |
| C9 | `Cromwell_latrun_2.jpg`: [Cromwell-latrun-2.jpg](https://commons.wikimedia.org/wiki/File:Cromwell-latrun-2.jpg), Bukvoed, CC BY 2.5 | right, three-quarter front, in sunlight | Shape in hard sun; idler, sprocket, open cupola. Gun is a dummy, sand paint, different mantlet cover: use for silhouette only |
| C10 | `A_Cromwell_Mk_V_tank_of_4th_County_of_London_Yeomanry_22nd_A.jpg`: [A Cromwell Mk V tank of 4th County of London Yeomanry, 22nd Armoured Brigade, 7th Armoured Division, leads a column of armour and soft-skin vehicles inland from Gold Beach, Normandy, 7 June 1944. B5251.jpg](https://commons.wikimedia.org/wiki/File:A_Cromwell_Mk_V_tank_of_4th_County_of_London_Yeomanry,_22nd_Armoured_Brigade,_7th_Armoured_Division,_leads_a_column_of_armour_and_soft-skin_vehicles_inland_from_Gold_Beach,_Normandy,_7_June_1944._B5251.jpg), No 5 Army Film & Photographic Unit, Midgley (Sgt), Public domain | right, three-quarter front, from above and far, in motion | Our division on 7 June 1944: three men out of the turret, aerial, wading trunks, cables and sheets on the nose, `T121766W`, pale dust on the road |

### What is still missing
Commons refused nearly everything after the first pictures (again and again "wait 600 seconds"), so there are 10 pictures, not 15. Not covered by any of them: **an exact side view, straight rear, view from above, turret roof, the exhaust cowl, in motion at speed, firing, knocked out, crew close up**. The turret's length and width are therefore the weakest numbers here.

To fetch next, in this order (`pictures.py get "File:<title>" /root/refs/cromwell 1280`); titles come from the Commons categories, none of these was looked at:
- Cromwell and Centaur Tanks H35010.jpg, H35014, H35016, H35017, H35019, H38868 (same title form): official pictures, probably taken from all sides
- Tanks and Afvs of the British Army 1939-45 STT5248.jpg, MH4102, MH9333, KID973 and Tanks and Armoured Fighting Vehicles of the British Army 1939-45 MH3651.jpg, MH3665, MH3666: likewise
- A Cromwell tank of 7th Armoured Division, Normandy, 30 July 1944. B8183.jpg and Cromwell Tanks in Nw Europe 1944-45 B8182.jpg: our division, in the field
- A Cromwell tank crew of 4th County of London Yeomanry, 7th Armoured Division, preparing a meal in front of their vehicle, Normandy, 17 June 1944. B5681.jpg: crew and dress
- Bundesarchiv Bild 101I-738-0276-25A, Villers-Bocage, zerstörter Cromwell-Panzer.jpg and 101I-738-0275-02 (Villers-Bocage, zerstörte britische Panzer): wrecks
- The Tank Museum (2349).jpg and The Tank Story floor (4536217571).jpg: perhaps from above
- Desert Rats Memorial - geograph.org.uk - 2189533.jpg and Tank Memorial To 7th Armoured Division Desert Rats - geograph.org.uk - 299378.jpg: a Cromwell in the open with the division's signs
- Tank turret (Cromwell Cantaur Tank Mk VIII) at Athens War Museum on November 22, 2022.jpg: turret alone
- Winston Churchill during the Second World War H37169.jpg
- Cromwell in the Kubinka Museum.jpg

## 7. Sources
- [S1] wardrawings.be, Cromwell Mk.IV data. [S2] tankarchives.com, "Cromwell: English Dictator in Soviet Fields" (1524 mm) and Fletcher and Harley, Osprey New Vanguard 104, extract. [S3] alternatehistory.com, forum
- [S4] search extract from ukdefenceforum.net or armorama (14 in, 101 mm pitch, 124 links) and wardrawings.be (126 links, 3.734 m). [S5] onwar.com, Cromwell IV. [S6] hlj.com and britmodeller.com. [S7] tapatalk.com/groups/missinglynx, citing the Tank Museum's book: 125 links, 126 when new
- [S8] tapatalk.com/groups/missinglynx and britmodeller.com: 20 teeth, 18 with the wider track. [S9] search extract on the Crusader. [S10] search extract on the QF 75 mm (calibre length disputed)
- [S11] tapatalk.com/groups/missinglynx and track-link.com on the cowl. [S12] search extract citing A.C.I. 533. [S13] scalemates.com colour pages
- [S14] tankarchives.com, as above. [S15] tapatalk.com/groups/missinglynx, "7 AD marking". [S16] dakkadakka.com and missing-lynx.com on the 4th CLY; fireandfury.com/britinfo/divmarkings.pdf for the places. [S17] hmvf.co.uk, 43rdrecce.co.uk, iwm.org.uk
- [W1] Wikipedia, "Cromwell tank". [W2] Wikipedia, "British military vehicle markings of World War II"
