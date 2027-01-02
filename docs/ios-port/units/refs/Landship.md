# Reference sheet: Landship (British heavy tank Mark IV, male, 1917)

Pictures: `/root/refs/landship/` (outside the repository; author, page and licence in the `.json` beside each and in the table below).
Axes: **x to the tank's left, y to its rear, z up, metres; origin on the ground under the lowest point of the tracks, in the middle of the length. The front looks towards -y.** The tank is symmetrical about x = 0, so only positive x is given.
Marks: **[W]** read in Wikipedia or Commons, **[S]** excerpt of a web search (page not opened), **[M]** measured here in a photograph, **[C]** calculated, **(g)** general knowledge without a source.

## Which one, and why

**Mark IV male, standard of late 1917: short 6-pounder guns, unditching rails and beam.** For England and as the generic landship.
- It was the most numerous British tank of the war: 1,220 built, 420 of them males [W]; 460 went forward at Cambrai [W]. It also met the first German tank, at Villers-Bretonneux [W].
- One stands in Brussels in the paint of 1918, never restored (Lodestar III, number 4093) [S]: the only original colour there is. Most call it chocolate brown, one line of the landships site dark green. Of our two photographs the newer one reads clearly brown, the older one neutral grey with a green tinge on the nose: brown is the better founded, not proven.
- Male, not female: guns in the sponsons are what the eye looks for. The hull, tracks and sponson are the same on the **Mark V male**, of which Commons has an almost square-on side view 1,144 pixels wide. That picture gives the outline below.

Mark V instead? Same outline. It adds a second cabin with hinged sides on the roof behind the driver's cab, a louvred radiator opening low on each side towards the rear, and a machine gun in the rear wall [W]. Leave all three off a Mark IV.

## Usually drawn wrong

1. **The outline is not a parallelogram.** The top run is one long flat arch, highest about a third back from the front. The bottom run is a shallow curve: it touches the ground only in the middle, and the tail hangs 0.3 m clear.
2. **There are no wheels to see.** The rollers sit inside the frame. From the side one sees a smooth riveted wall with the track running round its edge.
3. **The track plates are broad, flat and shallow with a rounded lip**, like roof tiles, each overlapping the next; not tractor cleats. Cleats ("spuds") were extras on every third, fifth or ninth plate [S].
4. **The guns are not in round turrets on stalks.** The sponson is a riveted box with a cut-away front corner; in it stands an upright curved shield that turns with the gun.
5. **Short gun.** The barrel shows only 0.7 m outside the shield. The long naval barrel belongs to the Mark I.
6. **No steering tail with two wheels.** That was the Mark I of 1916.
7. **The cab is narrow** and stands *between* the track horns, not across them.
8. Published heights of 2.48 to 2.49 m cannot be the roof of the cab: in the side view the tracks alone stand 2.35 to 2.4 m high and the cab is clearly higher. Build the cab roof at 2.66.

## Pictures

| File in `/root/refs/landship/` | View | What it teaches | Title, author, licence |
|---|---|---|---|
| `British_Mark_V_male_tank.jpg` | **right side, square-on**, muddy | The elevation to match: outline, sponson, gun. Measured. Mark V: ignore rear cabin and louvre | [British Mark V (male) tank.jpg](https://commons.wikimedia.org/wiki/File:British_Mark_V_(male)_tank.jpg), Department of Tank Design and Experiment, public domain |
| `Mark_IV.jpg` | front left, low | Track plates and their rivets, idler adjuster, cab with visor, rails, beam with chains, sponson with gun, open rear door, silencer stub | [Mark IV.jpg](https://commons.wikimedia.org/wiki/File:Mark_IV.jpg), Paul Hermans, CC BY-SA 3.0 |
| `Mark_IV_03.jpg` | rear left | Original brown, number 4093, round covers over the sprocket shaft and gears, roller guards, track seen from behind, rails running down the back, beam | [Mark IV 03.jpg](https://commons.wikimedia.org/wiki/File:Mark_IV_03.jpg), W2k2, CC BY-SA 3.0 |
| `MarkIVTankWithUnditchingBeam1917.jpg` | front right, in use | The front between the horns, visors, beam hanging in its chains before the tracks take it under, trench | [MarkIVTankWithUnditchingBeam1917.jpg](https://commons.wikimedia.org/wiki/File:MarkIVTankWithUnditchingBeam1917.jpg), British Government, public domain |
| `Mark_V.jpg` | front left, clean | Red and white stripes, "H41", rivet lines, rollers behind their slotted guards, shield from outside, sponson with vision slits and ball mount | [Mark V.jpg](https://commons.wikimedia.org/wiki/File:Mark_V.jpg), TankMuseum, CC BY-SA 4.0 |

Only five pictures: Commons and Wikipedia asked several times to come back later, and the agreed number of returns was used up. **To fetch next**, in this order (`pictures.py get "File:<title>" /root/refs/landship 960`; titles from the Commons categories, not looked at): `Mark IV (Excellent) left 2017 Bovington.jpg` (a true side view of our tank), `Mark IV (Excellent) rear-left 2017 Bovington.jpg`, `Mark IV (Excellent) front-left 2017 Bovington.jpg`, `Munster A7V Wotan Seite (dark1).jpg`, `Mephisto A7V in AWM front view.jpg`, `Sturmpanzerwagen Oberschlesien (Zeichnung).png` (drawing), `Bundesarchiv Bild 104-0941A, Bei Cambrai, zerstörter englischer Panzer Mark I.jpg` (wreck), `The Battle of Cambrai, November-december 1917 Q6433.jpg`. Never ask for a width above the picture's own: for small drawings that path is refused with a wait of 600 seconds.

## Dimensions

| What | Metres | Source |
|---|---|---|
| Length over the tracks | **8.05** (26 ft 5 in) | [S] Wikipedia, tanks-encyclopedia, historyofwar |
| Width over the sponsons, male | **4.12** (13 ft 6 in). Others: 4.19, 3.91 | [S] |
| Width over the tracks, without sponsons | 2.50 ± 0.10 | [M] perspective of the horns in `MarkIVTankWithUnditchingBeam1917.jpg`, track width taken as 0.52 |
| Height, cab roof | 2.66. Published: 2.70 [S], 2.49 [S] | [M], see above |
| Height of the tracks at their highest | 2.38, at y = -1.2 | [M] side view, 2.44 with mud |
| Track width | 0.52 (20 1/2 in) | (g); ratio to length fits [M] |
| Track pitch | **0.1905** (7 1/2 in) | [S] landships forum |
| Plates per side | **90** | (g); a modeller counted 89 [S]. 90 x 0.1905 = 17.15; the outline below is 17.4 to 17.7 long with mud [C]. Good |
| Thickness of a track plate | 0.006, pressed | [S] |
| Rollers | 26 a side, unsprung, hidden | [W] for Mark I |
| Gun | 57 mm, bore 1.324 long (23 calibres), whole tube about 1.52 | [S] Wikipedia, QF 6-pounder 6 cwt |
| Armour | 6 to 12 mm, so edges look **thin** | [W] |
| Weight, crew, speed | 28.4 t, 8 men, 6 km/h (3.7 mph) | [W], [S] |

Method: in the side view the tracks measure 942 px from tail to horn; 942 px = 8.05 m gives 117.0 px/m. The front stands a little nearer to the camera, so heights at the horn read about 2 % too great.

## The shape in coordinates

**Outline of the track**, outer face of the plates, going round from the horn over the top (y, z) [M]:

| Point | y | z | | Point | y | z |
|---|---|---|---|---|---|---|
| horn, foremost | -4.03 | 1.78 | | tail, hindmost | 4.03 | 0.65 |
| horn, upper bend | -3.83 | 2.12 | | tail, lower bend | 3.91 | 0.36 |
| | -3.61 | 2.22 | | | 3.31 | 0.26 |
| | -3.10 | 2.31 | | | 2.03 | 0.16 |
| | -2.25 | 2.37 | | | 0.74 | 0.07 |
| highest | -1.22 | 2.38 | | lowest, contact | -0.2 to -0.9 | 0.00 |
| | 0.0 | 2.35 | | | -1.39 | 0.08 |
| | 1.17 | 2.27 | | | -1.91 | 0.30 |
| | 1.77 | 2.18 | | | -2.42 | 0.57 |
| | 2.20 | 2.05 | | | -3.10 | 0.94 |
| | 2.71 | 1.74 | | horn, lower bend | -3.61 | 1.27 |
| | 3.31 | 1.30 | | | -3.91 | 1.56 |
| | 3.73 | 0.98 | | | | |

On soft ground let it sink 0.10 to 0.15: then 3 to 4 m of track touch, and it stops looking like a rocking chair.

**Track frame** (the side wall): the same outline drawn in by 0.09, as a flat box from x = 0.73 to x = 1.25. Plates of it meet at upright rows of rivets at y = -2.9, -2.3, -1.6, -0.9 (front edge of the sponson), +1.35 (its rear edge), +2.3, +3.0 [M, ±0.1]. Double rows of rivet heads 0.025 wide, 0.08 to 0.10 apart; one row along the whole edge.

**Hull between the frames** (x up to 0.73) [M, ±0.1, from the two front quarter views]:

| Plate | from (y, z) | to (y, z) |
|---|---|---|
| Cab front, upright, two visors | -2.95, 1.95 | -2.95, 2.62 |
| Glacis below the cab | -2.95, 1.95 | -3.45, 1.45 |
| Belly, rising to the nose edge | -3.45, 1.45 | -1.90, 0.45 |
| Floor, flat | -1.90, 0.45 | 2.60, 0.45 |
| Rear wall, sloping forward upwards, with a door and the fuel tank below it | 3.30, 0.55 | 2.55, 1.75 |
| Roof | 2.55, 1.75 to 1.2, 2.10 | -1.60, 2.15 |

**Driver's cab**: x = ±0.68, y = -2.95 to -1.60, roof 2.66 in front falling to 2.60. Side walls upright, the front corners square. In the front two visor flaps 0.33 wide and 0.28 high, hinged above, at x = ±0.40; between them the ball for a Lewis gun; narrow slits 0.02 x 0.20 in the front and sides; one round pistol port 0.18 across on each side [M from `Mark_IV.jpg`].

**Sponson** (x = 1.25 is the hull wall) [M]:

| Corner | x | y | z |
|---|---|---|---|
| Top, hull wall, front | 1.25 | -0.88 | 2.03 |
| Top, outer, front | 2.06 | -0.20 | 2.00 |
| Top, outer, rear | 2.06 | 1.34 | 1.97 |
| Top, hull wall, rear | 1.25 | 1.34 | 2.00 |
| Lower edge of the upright walls | as above | as above | 0.89 |
| Bottom, outer, front / rear | 1.62 | -0.50 / 0.95 | 0.44 |
| Bottom, hull wall | 1.25 | -0.75 / 1.20 | 0.44 |

Opening for the gun: the front corner is cut out from z = 0.95 to 1.88, in the slanting front face and 0.55 along the outer face. In it stands the **shield**: an upright cylinder, 0.75 across, 0.93 high, with an oval slot 0.22 wide and 0.45 high for the barrel and a sight slit beside it. Behind it in the outer face, at y = 1.02, z = 1.53, a ball 0.22 across for the Lewis gun. In the rear wall a door 0.55 x 1.15 that opens to the rear (open in `Mark_IV.jpg`).

**Gun**: axis of the bore at **z = 1.39**, trunnion at about x = 1.72, y = -0.45. Visible barrel 0.66 to 0.70 long, outside 0.115 in front of the shield, 0.10 at the muzzle with a low ring 0.13 across [M]. Muzzle at y = -1.20 when it looks ahead: the barrel does not reach the horn.

## Running gear

| Part | y, z of the axis | Size |
|---|---|---|
| Idler, in the horn | -3.40, 1.70 | 0.95 over the plates [C from the bend]; its bearing block sits in a slanting slot 0.55 x 0.22 with a heavy screw: the track adjuster, the most visible fitting of the horn |
| Sprocket, in the tail | 3.55, 0.70 | 0.75 over the plates; outside only a round flanged cover 0.28 across with a hexagon in the middle |
| Gear cover in front of it | 2.75, 1.10 | round, 0.26 across, with a chain and padlock |
| Large round cover | 1.55, 1.35 | 0.32 across, bolts all round |
| Rollers | along the lower run, every 0.27 m | seen only through slots in a strip 0.12 high along the lower edge of the frame |

**Track plate**: 0.52 wide, 0.19 long, slightly arched. Its front edge is rolled up into a rounded lip 0.03 high over the whole width; two rows of four or five rivet heads 0.03 wide. 90 a side, no gaps, no teeth outside. Model one plate and repeat it along the curve. On the upper run the plates lie on a rail and hang through not more than 1 cm.

## Roof and fittings
- **Two unditching rails**: flat iron 0.06 x 0.10 on edge. Each starts at the inner side of the horn (y = -3.2, z = 2.0), rises at 40° to the level of the cab roof (z = 2.75 at y = -2.6), runs level to y = 0.6, then falls with the back to y = 2.9, z = 1.5. At x = ±0.95 [M].
- **Beam**: squared timber with iron sheet on its edges, 2.9 long, 0.25 x 0.20 [M, ±0.2], lying across the rails behind the cab at y = 0.9, z = 2.85 to 3.05, with a length of heavy chain and a screw shackle at each end.
- **Silencer and exhaust pipe** on the roof in the middle, 0.20 thick, running to the rear; the outlet stub stands at y = 0.9. Rust red to burnt black.
- Roof hatch, a small folding semaphore or flag staff (g), towing shackle in the middle of the nose edge, brackets with rings at both ends of the hull.
- Stowage in the field: petrol cans of 2 gallons, tarpaulin roll, coil of rope, spare plates, at Cambrai a **fascine** on the cab: a bundle of brushwood bound with chain, about 3 m long and 1.4 m thick (g). Three of these tricks tell one tank from the next.

## What moves
- Tracks at 6 km/h at most, 3 to 4 in the field. **Nothing is sprung**: the hull pitches as one piece. Over a bank it climbs until the middle is past the edge, hangs a moment and drops with a blow.
- Steering: it stops one track and swings; up to the Mark IV this took four men and a halt [W]. Animate turns as stop, pivot, go on.
- Sponson gun: 100° in all; only the gun on the tank's **right** could fire straight ahead [S]. So the left one starts 5 to 10° outwards. Elevation about -10° to +20° (g).
- Machine guns in their balls: ±45° (g). Visors and doors on hinges.

## Firing
One man lays the gun with his shoulder, one loads by hand from racks. Aimed shots every 5 to 6 s (g). Recoil about 0.10 m, back at once (g); hardly any muzzle flash, thin white smoke that clings to the shield. Between shots the machine guns stutter.

## Wrecked
- Petrol stood high in the horns on the Mark I; the Mark IV has the tank outside at the rear (g). Burnt tanks are brown all over, plates bulged, rivets sprung, roof blown open.
- Typical poses (g): nose down in a shell hole with the tail in the air; one track off and lying behind like a carpet; sponson torn off and the square hole open; sunk to the sponsons in mud.
- Smoke: black and greasy from the roof and rear, a low flame behind the cab.

## Crew
Eight: commander and driver side by side in the cab, four gunners, two gearsmen [W]. In the open stand at most a head out of the roof hatch and one man at the sponson door. Brown service dress or stained overalls (g), sleeves rolled. Helmet: brown **leather skull cap** with a ridge, or the steel Brodie helmet; the **splinter mask** of steel and leather with slits for the eyes and a fringe of chain mail over mouth and chin [S Tank Museum, AWM]. It was hot, up to 50 °C [S]: they come out red in the face.

## Paint and markings
- One colour from late 1916: dark brown [W]; the Tank Museum calls it "neutral brown" [S]. Solomon's four-colour pattern of pink, grey, green and brown is for the Mark I of 1916.
- Number of 4 figures in yellow or white at the rear of both sides, 0.17 high: "4093" [W], `Mark_IV_03.jpg`. Battalion letter and number ("H41") 0.35 high on the side in front of the sponson. Name in front of it or on the nose ("LODESTAR III"); each name starts with the letter of the battalion.
- From 1918 **white, red, white upright stripes** on the horn sides, each about 0.45 wide, and often on the cab roof, because the Germans used captured tanks [W]. Very good to see from above: recommended.

Measured with `pictures.py measure`, linear RGB, median (10 to 90 % of green):

| What | Picture | Linear RGB | Green |
|---|---|---|---|
| Side of Lodestar III, paint of 1918, warm light | `Mark_IV_03` | 0.164 0.083 0.054 | 0.065 to 0.100 |
| The same near the tail | `Mark_IV_03` | 0.110 0.064 0.043 | 0.018 to 0.077 |
| Front of the same tank, older photograph, cold light | `Mark_IV` | 0.062 0.063 0.054 | 0.044 to 0.088 |
| Museum paint of the Mark V ("khaki brown") | `Mark_V` | 0.176 0.129 0.062 | 0.118 to 0.135 |
| Red stripe | `Mark_V` | 0.227 0.002 0.014 | |
| White stripe | `Mark_V` | 0.538 0.502 0.431 | |
| Bare worn track plate, edge light | `Mark_V` | 0.402 0.396 0.426 | 0.023 to 0.685 |
| Yellow number | `Mark_IV_03` | 90 % value 0.280 0.143 0.079 | |

Use for the paint **0.115 0.078 0.048**: between the two photographs of the original, a dull chocolate brown, a little lighter than wet earth. Mud on the lower half: 0.16 0.12 0.08 dry (g). Plates polished by use: metal, 0.40, only on lips and rivet heads.

## Other nations

| | **Germany: A7V** (1918) | **France: Renault FT** (1917) |
|---|---|---|
| Why | The only German tank built in numbers: 20 [W] | The tank all later ones come from, and quite another silhouette |
| Length, width, height | 7.34, 3.00 to 3.06, 3.30 [W] | 4.10, with tail 5.00; 1.74; 2.14 [S] |
| Shape | An iron shed on tracks. Side walls in two slopes, widest at mid height, leaning in above and below; front and rear pointed in plan, like a ship's bow; flat roof with a square cab with visors in the middle | Small upright hull between two long side frames with a **large idler in front**, 1.1 across (g), and a small sprocket behind; nose in steps; tail skid of two arms |
| Armour | 30 front, 15 sides, 10 roof [W] | 8 to 16 mm (g) |
| Track | Hidden: the hull skirts come to 0.2 to 0.4 m above the ground [W]; 30 road wheels a side in three bogies, sprung [W]; plates 0.50 wide (g) | 0.34 wide, 32 links a side [S]; pitch 0.25 (g); nine small rollers a side below (g) |
| Guns | One 57 mm Maxim-Nordenfelt low in the front, pivot 1.5 m above the ground (g); six MG 08: two a side, two behind [W] | One 37 mm short gun or 8 mm machine gun in a one-man turret that turns **all round**, by hand |
| Crew | 18, up to 25 [W] | 2 |
| Speed | 15 km/h on roads, 5 in the field [W] | 7.5 km/h (g) |
| Paint | Field grey, often with patches of red brown and ochre; crosses pattée, later straight bars; names ("Wotan", "Mephisto") and a skull on the front (g) | Blotches of ochre, dark green, brown and pale blue-grey, outlined in black; card symbols (ace of spades, hearts) on the turret or frame for the section (g) |

The Saint-Chamond would be the heavy French one: a hull far longer than its tracks, 75 mm gun in the nose, 23 t, 9 men, electric drive [W]. It hung up on every trench [W]. The FT is better documented, and reads better at the size of a counter.

## Sources
Wikipedia: Mark IV tank; Mark V tank; British heavy tanks of the First World War; A7V; Renault FT; Saint-Chamond (tank) [W, read as text]. Excerpts [S]: [tanks-encyclopedia, Mark IV](https://www.tanks-encyclopedia.com/ww1/gb/tank_MkIV.php) · [historyofwar, statistics](https://www.historyofwar.org/articles/weapons_tanks_ww1.html) · [historyofwar, Mark IV](https://www.historyofwar.org/articles/weapons_mk4.html) · [landships forum, track pitch](https://landships.activeboard.com/t29416515/tank-track-pitch/) · [landships forum, track plates](https://www.landships.activeboard.com/t70891822/large-scale-track-plates-for-mk1-iv-tanks/) · [landships, the colour of tanks](https://sites.google.com/site/landships/home/general-tank-information/the-colour-of-tanks) · [Tank Museum, paint](https://tankmuseum.org/article/paint-and-camouflage-in-wwi/) · [Tank Museum, splatter mask](https://tankmuseum.org/article/stickler-splatter-mask) · [Wikipedia, QF 6-pounder 6 cwt](https://en.wikipedia.org/wiki/QF_6-pounder_6_cwt_Hotchkiss) · [ifelix, Lodestar III](https://ifelix.net/mark-iv-tank-lodestar-iii).

## Not found, and hosts wanted
- **No dimensioned drawing.** The coordinates rest on one side photograph of a Mark V and two front quarter views; the plates between the horns and the rear wall are the weakest (±0.1 m). Wanted: `landships.activeboard.com` and `sites.google.com/site/landships` (drawings with measures, among them track and beam), `discovery.nationalarchives.gov.uk` (chart of side elevations of all British tanks with dimensions).
- No view from above, none of the roof or the straight rear.
- Traverse and elevation limits, recoil and rate of fire of the sponson gun: only the 100° are published.
- `tankmuseum.org` and `awm.gov.au` would settle the markings of a named tank.
