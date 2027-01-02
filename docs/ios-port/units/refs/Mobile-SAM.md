# Reference sheet: Mobile SAM (M48 Chaparral; 2K12 Kub)

Pictures: `/root/refs/mobile-sam/` (outside the repository; author, page and licence in the `.json` beside each).
Axes: **x to the vehicle's left, y to its rear, z up, metres; origin on the ground, in the middle of the track on the ground, x = 0 in the middle of the hull. The front looks towards -y.**
Marks: **[W]** read in Wikipedia or Commons, **[S]** excerpt of a web search (page not opened), **[M]** measured here in a photograph, **[C]** calculated, **(g)** general knowledge without a source.

## Which one, and why

- **Generic and America: M48 Chaparral**: carrier M730 (a flat relative of the M113) with the launching station M54. Four rockets on open rails to the left and right of a glass dome with a man in it. In service 1969 [W]. Its carrier is published down to the links, and a clear free photograph gives all plates and the launcher.
- **Russia: 2K12 Kub (SA-6), launcher vehicle 2P25**: three big rockets side by side in the open on a low tracked hull. The best-looking of them all at the size of a counter; used by some twenty armies, seen in 1973 over the Suez Canal (g). For Egypt, Arabia, Persia and the like take the same in sand.
- Why not the others: **Crotale** has its rockets in closed tubes, **9K33 Osa** in six boxes on a boat-like six-wheeler, **Hawk** on its carrier (M727) shows three fine rockets too, but it was a rare vehicle beside the towed launcher (g) and was not followed up. Both chosen vehicles show bare rockets with fins: that is what says "anti-aircraft missile" from far away.

## Usually drawn wrong

1. **Kub: on the march the rockets point to the rear.** Tails and red covers over the driver, white noses over the stern. To fire, the launcher turns round and rises.
2. Kub: the **sprocket is at the back**, the plain idler in front. The Chaparral has it the other way round.
3. Kub: the radar is **not** on this vehicle; it rides on another (1S91) [W]. Put no dish on the launcher.
4. Kub: the rockets lie **level side by side**, all three at one height, 1.05 m apart; not stacked in a triangle.
5. Kub: the first road wheel stands apart from the second; the other five are evenly close.
6. Chaparral: four rockets in **two pairs, one above the other**, left and right of the cabin; not four in a row.
7. Chaparral: the cab is only the **front half**; behind it the hull is a flat open bed 0.65 lower, and the launcher stands over the rear half.
8. Chaparral: the rockets are **thin**: 0.13 by 2.9 m. The fins are large in comparison: 0.63 from tip to tip.

## Pictures

| File in `/root/refs/mobile-sam/` | View | What it teaches | Title, author, licence |
|---|---|---|---|
| `M730_Chapparal_hatzerim_1.jpg` | front left, eye height; launcher raised and turned 13° to its right | Hull, nose with folded hoops, lamps in sunk corners, cab, flat bed, wheels, sprocket, launcher with four rockets, rails, fins. Measured. Israeli: leave out number and Hebrew | [M730-Chapparal-hatzerim-1.jpg](https://commons.wikimedia.org/wiki/File:M730-Chapparal-hatzerim-1.jpg), Bukvoed, CC BY 2.5 |
| `2P25_2K12_VS3.jpg` | front right, eye height; rockets in the position of march | Whole Kub: wheels, tracks, side boxes, nose with both hatches open, rocket tails, guard rails, air drum, three-colour paint of Serbia. Measured | [2P25 2K12 VS3.jpg](https://commons.wikimedia.org/wiki/File:2P25_2K12_VS3.jpg), Srđan Popović, CC BY-SA 4.0 |

Two pictures only: Commons and Wikipedia asked several times to come back later and the agreed number of returns was used up. **To fetch next** (`pictures.py get "File:<title>" /root/refs/mobile-sam 960`, none was looked at): `Chaparral mount and carrier-chassis.png` (drawing, by its title) · `Chaparral, towed and self-propelled side view.jpg`, `… rear view.jpg` · `US MIM-72 Chaparral SAM vehicle in Germany 1977.jpg` (public domain) · `M48 Chaparral Surface to Air Missile System Operator Desert Storm.jpg` (man in the dome, public domain) · `2K12 Kub backside at Central Museum of Russian Armed Forces.jpg` (Yuriybrisk, CC BY-SA 3.0) · `3M9 9M38M1 9M317 9M317ME profile view drawing (Russian captions).svg` (drawing of the rocket; ask for a width below its own) · `288a-SA-6-GAINFUL.jpg` · `SA-6 'KUB' missile system exercise!.jpg` (firing, public domain).

# M48 Chaparral

## Dimensions

| What | Metres | Source |
|---|---|---|
| Length | **6.06** (238.5 in) | [S] afvdatabase |
| Width over the track covers | **2.69** (105.75 in) | [S] |
| Height over the cab, launcher down | **2.68** (105.5 in); over the canvas 2.89 | [S] |
| Launcher up, top of the dome | 3.9 | [M] |
| Ground clearance | 0.41 | [S] |
| Track on the ground; gauge | **2.82** (111 in); **2.16** (85 in) | [S] |
| Track width, pitch, links | 0.381 (15 in), 0.152 (6 in), **65** a side | [S] |
| Road wheels | **5** a side, double, 0.61 | number [S]; size [M] 0.61 |
| Weight, crew | 12.8 t [S]; 5 [S], 4 (g) | |
| Rocket MIM-72 | **2.90 to 2.91 long, 0.127 across, fins 0.63 to 0.64**, 86 kg | [W], [S] |

Method: camera solved from 26 points with track contact, wheel size and the length of the rocket as scale; mean error 1.5 px at 1 px = 0.7 cm. Trust ±0.05.

### Running gear

| Part | y | z | Size |
|---|---|---|---|
| Sprocket, **front**, 10 teeth [S] | -2.00 | 0.50 | 0.50; plate with six round holes, teeth show outside |
| Road wheels | **-1.41, -0.70, 0.0, 0.70, 1.41** | 0.345 | 0.61; plain shallow dish, bolts round the hub |
| Idler, rear | 2.07 | 0.39 | 0.50 |
| No return rollers | | | the upper run lies on the wheels' tops and sags |

Belt of these circles 9.8 m, 65 x 0.152 = 9.9 [C]. Track from x = 0.89 to 1.27. Single steel links with a rubber pad; rust brown at rest.

## Hull in coordinates [M]

**Side plate**, flat, x = ±1.34, outline (y, z):
(-2.87, 1.94) roof in front · (-2.30, 2.05) · (-0.50, 2.05) end of the cab · (-0.42, 1.40) down to the bed · (2.79, 1.40) rear end · (2.80, 0.98) · (-2.18, 0.95) lower edge along the track · (-2.39, 0.81) lowest corner · (-2.82, 1.40).

| Plate | |
|---|---|
| Front | from (y -2.87, z 1.94) down to (-3.00, 1.45), full width, then a lower plate x ±1.0 back to (-2.60, 0.45). On it two sunk round lamp holes 0.35 across at x = ±1.05, z = 1.65; two spare track links; a long tube with towing eyes at z = 1.40; engine grille in the roof |
| Cab roof | from y = -2.87 to -0.50; two hatches (g); in the travel order canvas with side windows |
| Cab rear wall | y = -0.45, upright |
| **Bed** | x ±1.34, y = -0.42 to 2.79, z = 1.40, rim 0.10 high, a row of lashing brackets every 0.35, wooden slats |
| Floor | x ±0.87, z = 0.41 |
| Rear (g) | upright, tail lamps, steps |

**On the nose**: four steel hoops, nested, folded forwards, 2.6 wide: they span the bed and carry the canvas on the march. Two shelves of bars in front of the nose hold them; webbing straps hang down. On the side: fuel or tool door 0.90 x 0.63 at y = -2.34 to -1.44; square step hole; shovel bracket.

## Launcher M54 [M; own axes: X to its left, Y to its rear, from its axis of turning at x = 0, y = 1.01]

| Part | X | Y | z (raised) |
|---|---|---|---|
| Round base and lifting column | radius 0.45 | 0 | 1.40 to 2.18 |
| Body, rear part | ±0.45 | -0.85 to 0.78 | 2.18 to 2.97 |
| Body, narrow front box | ±0.30 | -1.57 to -0.82 | 2.22 to 2.81 |
| **Glass dome** of the gunner, half a barrel | ±0.40 | -0.75 to 0.90 | 2.97 to 3.90 |
| Upper rockets, axis through | ±0.71 | 0 | 3.31 |
| Lower rockets, axis through | ±0.71 | 0 | 2.77 |

Hinge of the rails at Y = 0, z = 3.04 [C]. With the rails level the noses stand at Y = -1.15 (upper) and -1.30 (lower), the tails at 1.75 and 1.60. Each rocket **hangs on the outer side of a rail** about 2.2 long and 0.10 high (g); the rail's end reaches past the nose as a forked tip.
**On the march** the whole turret sinks about 1.0 into the bed (published height 2.68 against 3.9 measured [C]): only the dome and the upper rockets look out, under canvas.
**Rocket**: glass nose, half a ball; body in rings: seeker 0.45, fuze 0.25, then the motor in olive or sand (g); four small steering fins behind the nose, each 0.25 x 0.20, sharply swept; four tail fins 0.55 long, cut trapezoid, two of them with small wheels at the corner (g). The fins in the picture are deep blue, the body olive yellow. Eight spare rockets lie under the launcher, fins off [W].

## What moves, and firing
- Turret **360°**, rails **+90° to -9°** [W]; 60 to 90° a second looks right (g). It follows an aeroplane smoothly, rails and turret together.
- It fires **one rocket at a time**; next after 5 s (g). The man in the dome aims. Flame yellow, short; the rocket is off its rail in 0.2 s; white smoke in a curl behind the vehicle, **thin trail** (later motors without smoke [S]).
- Reload four by hand, two men to a rocket: **5 minutes** [S, a forum quoting FM 44-4].
- Drive: 61 km/h (g). Torsion bars, short travel 0.20 (g).

# 2K12 Kub, launcher 2P25

## Dimensions

| What | Metres | Source |
|---|---|---|
| Length with rockets | **7.39** | [S] armyrecognition |
| Hull length | 6.79 to **6.81** | [S] armedconflicts; [M] 6.7 |
| Width | **3.18** (3.04 for the later 2P25M2) | [S] |
| Height | **3.45** with guard rails and rockets; 2.82 published for the M2 on the march | [S] |
| Weight, crew | 19.5 t, 3 | [W] |
| Ground clearance | 0.40 | (g); nose low edge 0.39 [M] |
| Chassis | GM-578, six road wheels a side | [W]; picture |
| Track on the ground | 3.83 | [M] |
| Road wheel | 0.67 over the rubber, 0.62 inside | (g), [M] |
| Track width; gauge | 0.38; 2.67 | (g), picture agrees |
| Rocket 3M9 | **5.80 long, 0.33 to 0.335 across, fins 1.245** | [S] |
| Rocket, weight | 599 to 630 kg | [S] |

Method: camera solved from 30 points with the length of the rocket and the width of the hull as the scale; error up to 3 px at 1 px = 0.5 cm. This camera is less firm than the others: other solutions with nearly as small an error make everything up to 5 % smaller. The one used gives the published height (guard rails at 3.4 to 3.55). So trust ±0.10, and what came out wider than the published 3.18 was cut back to it.

### Running gear [M]

| Part | y | z | Size |
|---|---|---|---|
| Idler, **front**, plain disc | -2.76 | 0.69 | 0.56 |
| Road wheels | **-1.91, -1.00, -0.27, 0.46, 1.18, 1.91**: a wide gap (0.9) behind the first, the others about 0.73. Even spacing does not fit the picture | 0.36 | 0.67; dish with ten pressed ribs, thin tyre |
| Sprocket, **rear** | 2.62 | 0.60 | 0.60 |
| No return rollers | | | upper run sags by 0.10 onto the wheels, z = 0.72 to 0.87 |

Track: open steel links with two rows of guide horns standing up between the wheels; about 0.13 pitch, 93 links (g). Outer edge x = ±1.52.

## Hull in coordinates [M]

| Part | Corner points |
|---|---|
| **Track cover**, a ledge | x ±1.55, from y = -2.75 to 2.97, z = 1.00, 0.04 thick |
| **Side wall with boxes** | x ±1.50, y = -2.60 to 2.90, from z = 1.05 to z = 1.60 in front, 1.75 from y = -1.4 on; lids with hinges, four large ones, rounded corners |
| **Deck** | z = 1.75, flat, y = -1.4 to 2.9 |
| **Nose, upper plate** | from y = -2.80, z = 1.65 down to y = -3.70, z = 1.17; x ±1.00 |
| Nose edge | y = -3.70, z = 1.17 to 1.05; towing cable lies on it in a loop |
| Nose, lower, **rounded like a boat** | from y = -3.70, z = 1.05 back to y = -3.05, z = 0.40; x ±1.05 |
| **Mud boxes** beside the nose | pressed tin with five ribs, x 1.0 to 1.59, y = -3.70 to -3.00, z 0.78 to 1.17, pointed below |
| Lamps | x ±1.35, y = -3.15, z = 1.40, under a sheet hood, two each |
| Rear (g) | upright, y = 3.0, doors of the gas turbine, two round exhausts |

**Two windscreens** in the nose plate, 0.85 x 0.60, x = -0.50 and +0.50: each has a steel lid that swings up on struts (open in the picture; shut in action). Behind them instruments in grey-green.
Right front corner of the deck: a **silver drum** 0.38 across, 0.28 high, x = -1.15, y = -2.15, z = 1.64 to 1.92: air intake with a green cap. Aerial, hand rails, rope along the left edge.

## Launcher [M; rockets in the position of march]

- **Turntable** low and round, 1.6 across, at y = 0.4 (g), z = 1.75 to 2.0. On it a neck and a cradle.
- **Cradle**: cross-box x ±1.20, 0.33 high (z 2.31 to 2.64), 0.35 deep at y = -2.65, closed by two lids; under it a trough with two thick bent hoses. Three rails run from it to the rear, each 0.20 high, 3.8 long.
- **Rockets**: axes at x = -1.05, 0, +1.05, z = 2.89; tails at y = -2.45, noses at y = 3.35. Highest fin tip z = 3.33.
- **Guard rails**: a bent tube cage outside the outer rockets, x ±1.35, two hoops each side, from y = -1.8 to 1.55, z = 2.16 to 3.45, tube 0.05.

**Rocket 3M9**: white pointed nose cone 0.45 long; slim body, a red band behind the seeker; four **wings in the middle**, small triangles that turn; four **large tail fins** with straight rear edge and cut tips, at 45°, like an X [picture]; **four air ducts** of the ramjet along the rear half, which make the body look thicker there (g); open tail 0.31 across with a **red cover** inside. Body the same green as the vehicle.

## What moves, and firing
- Launcher turns all round and rises to about 80° (g); typical for firing 30 to 45°, turned to the front or side. From march to ready: 180° turn and rise in 15 s looks right (g); battery set up within 15 minutes of arriving [W].
- One or two rockets at one target [W], 4 s apart [S]. Start: a huge yellow flame and a grey-brown cloud that hides the vehicle; the rocket leaves slowly for its size, after 3 to 5 s the ramjet takes over and the trail turns thin.
- **Reload 10 minutes** with the crane of a ZIL truck that brings three rockets [S], [W].
- Drive 44 km/h (g). Turning on the spot, soft torsion bars, nose dips.

## Wrecked, both
Rocket fuel burns white-hot and short: rails bent, rockets gone or lying about in pieces with the fins still on. The aluminium Chaparral carrier melts down to the tracks; the steel Kub keeps its shape, burnt to rust and pale grey, launcher hanging to one side (g).

# Crew and paint

- Chaparral: one man sits in the dome: helmet with earphones, goggles, suit in woodland. Others with binoculars beside the vehicle. Kub: driver and one man behind the open nose lids, black padded tank helmet, khaki overall (g).
- **Chaparral**: woodland four-colour or NATO three-colour (Mechanized-Infantry.md), tan in the Gulf; Israel sand-grey as in the picture. "US ARMY" small and black.
- **Kub**: Soviet plain green; here Serbia: yellow-green, red-brown, black in large patches, each road wheel in another colour (they were painted with the hull); number in white, 0.20 high, five figures. Syria and Egypt: sand with brown or green patches (g).

Measured with `pictures.py measure`, linear RGB, median (90 %):

| What | Picture | Linear RGB |
|---|---|---|
| Kub's rocket, plain green, half light | `2P25…` | 0.118 0.158 0.039 (0.256 0.317 0.123) |
| Kub's hoses and trough, sun | `2P25…` | 0.422 0.418 0.110 |
| Kub hull, light green, sun | `2P25…` | 0.316 0.300 0.074 |
| Kub hull, brown | `2P25…` | 0.260 0.120 0.041 |
| Kub hull, black | `2P25…` | 0.042 0.040 0.025 |
| Tail cover, red | `2P25…` | 0.454 0.069 0.033 |
| Nose cone, white, low sun | `2P25…` | 0.886 0.718 0.543 |
| Chaparral hull, grey sand, shade | `M730…` | 0.129 0.123 0.111 |
| Launcher, sand, sun | `M730…` | 0.305 0.279 0.230 |
| Upper rocket, sand | `M730…` | 0.329 0.312 0.262 |
| Lower rocket, olive yellow | `M730…` | 0.053 0.055 0.032 (0.102 0.102 0.069) |
| Fins, blue | `M730…` | 0.009 0.019 0.046 |

To use (albedo): Soviet green 0.075 0.095 0.030 (hue of the rocket, which has one plain paint, at the darkness usual for army green); Chaparral in US green: FS 34094, 0.076 0.089 0.058.

# Other nations

| | **France: Crotale** | **Russia, later: 9K33 Osa** |
|---|---|---|
| Carrier | P4R, four wheels, by Hotchkiss [W]; 6.2 x 2.7 x 2.0 without turret (g) | one vehicle with six equal wheels, 9.1 x 2.8 x 4.2 (g) |
| Weapons | four closed tubes, two each side of a round dish [W] | six boxes, radar drum on top |
| Radar | second vehicle carries the search radar [W] | on the same vehicle |
| In words | a slope-nosed armoured box, flat deck, small turret with a dish between two pairs of tubes | a boat on wheels with a tower |

England: no free picture or data sheet was looked for; tracked Rapier (on the M548, a sister of the M730, eight rockets in two open-ended boxes) would be right for the age and would share the Chaparral's hull (g).

## Sources
[afvdatabase, M730](https://afvdatabase.com/usa/m730.html) · [weaponsystems.net, M48 Chaparral](https://weaponsystems.net/system/759-M48+Chaparral) · [designation-systems, MIM-72](https://designation-systems.net/dusrm/m-72.html) · [DCS forum, reload time](https://forum.dcs.world/topic/149677-chaparral-sight-problems-and-combat-use) · [armyrecognition, SA-6](https://www.armyrecognition.com/military-products/army/air-defense-systems/air-defense-vehicles/sa-6-gainful-russia-uk) · [armedconflicts, 2P25](https://www.armedconflicts.com/-t654) · [ausairpower, 2K12](https://ausairpower.net/APA-2K12-Kvadrat.html) · [missilery.info, 2K12](https://en.missilery.info/node/12887), all [S]. Wikipedia: MIM-72 Chaparral, 2K12 Kub, Crotale (missile) [W].

## Not found, and hosts wanted
- Neither vehicle from the side or behind; the Kub with its launcher raised; the Chaparral sunk for the march. The place of the Kub's turntable and the height of its hinge are guesses.
- Limits of elevation and rate of turning of the 2P25; links and pitch of the GM-578.
- Wanted: `ausairpower.net` (dozens of photographs and drawings of the 2P25), `man.fas.org` (Worldwide Equipment Guide 2001: drawing in two views with measures), `afvdatabase.com` (M730 from all sides).
