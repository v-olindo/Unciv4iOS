# Reference sheet: Mechanized Infantry (M2 Bradley and a squad of three)

Pictures: `/root/refs/mech-inf/` (outside the repository; author, page and licence in the `.json` beside each).
Axes: **x to the vehicle's left, y to its rear, z up, metres; origin on the ground, in the middle of the track on the ground, x = 0 in the middle of the hull. The front looks towards -y.**
Marks: **[W]** read in Wikipedia or Commons, **[S]** excerpt of a web search (page not opened), **[M]** measured here in a photograph, **[C]** calculated, **(g)** general knowledge without a source.

## Which one, and why

**M2 Bradley of 1985 (M2 and M2A1 look the same), olive green, turret closed up or with two men in the hatches.** For America and as the generic one.
- Its data sheet is published down to the links of the track, and there is a sharp public-domain photograph of one on a road at Reforger 1985 from the front right, from which the plates below were measured.
- The M113 is easier to build, but it is a box with a machine gun. It reads as a transport; the Bradley reads as *fighting* infantry, which is what the unit is. Its front half also serves the M270 (see Rocket-Artillery.md): same track, same wheels, same grilles.
- **M2A2** (from 1988, Desert Storm) is the same hull and turret with steel plates on: see the list near the end. Build the M2 first, add the plates as separate parts.

## Usually drawn wrong

1. **The road wheels are not evenly spaced.** Two groups of three with a gap of 0.95 m in the middle, against 0.73 to 0.77 elsewhere. [M]
2. **The turret does not sit in the middle**: it is moved to the vehicle's right [S], and the missile box hangs on its *left*.
3. **The side is one tall flat wall** from 0.66 to 1.72 m, with a hinge line at 1.10. The road wheels show whole below it, the upper run of the track not at all; in front the skirt is cut off at a slant and leaves the sprocket open.
4. The rear third of the side is **lower** (1.46 against 1.72), with a slanting step; above it the wall leans inwards and carries the round vision blocks and firing ports.
5. The gun barrel is **thin** (0.06 m) and comes out of a fat rounded rotor; drawn thick, the vehicle becomes a light tank.
6. The glacis carries **two fields of slanted louvres**, left and right, with the headlights in wedge-shaped boxes under them, and a long round tube across the nose.
7. Commander and gunner sit **side by side** and high. Seen on the march they stick out to the chest.

## Pictures

| File in `/root/refs/mech-inf/` | View | What it teaches | Title, author, licence |
|---|---|---|---|
| `M2_Bradley_Reforger_1985.jpg` | front right, eye height, driving | Everything above: hull, skirts, wheels in two groups, louvres, lamps, nose, rotor with barrel, smoke dischargers, sight box, hatches open, two men with helmets, aerials with pennants, plain green. Measured | [M2 Bradley Reforger 1985.JPEG](https://commons.wikimedia.org/wiki/File:M2_Bradley_Reforger_1985.JPEG), author unknown, US Department of Defense, public domain |

One picture only. Commons and Wikipedia asked several times to come back later and the agreed number of returns was used up. **To fetch next** (`pictures.py get "File:<title>" /root/refs/mech-inf 960`; none was looked at):
`M2A2 Bradley on captured equipment exhibition in Moscow (front view).jpg` (CC0) · `M2A2 Bradley.jpg` (Matt Zalewski, CC BY-SA 4.0) · `M2A1 Bradley TOW.jpg` (missile leaving, launcher up, public domain) · `M2A2 ODS-SA Bradley Fighting Vehicle.JPG` · `Destroyed M2A2 Bradley.JPEG` · `BMP-2 NVA.JPG` (Billyhill, CC BY 3.0) · `2A42 - 30 mm autocanon in turret of BMP-2 IFV.jpg` · `Marder1A3.6.jpg` and `Marder1A3 Heck.jpg` (Sonaz, CC BY-SA 2.0 de; the second shows the ramp down). The side, the rear with its ramp, the roof and dismounting men are seen in no picture here.

## Dimensions

| What | Metres | Source |
|---|---|---|
| Length | **6.45** (M2); 6.55 (M2A2) | [S] |
| Width over the side plates | **3.20** (126 in); M2A2 3.28 | [S] afvdatabase; howstuffworks |
| Height over the commander's hatch | **2.97** (117 in) | [S] afvdatabase |
| Turret roof | 2.72 to 2.78 | [M] |
| Top edge of the side plate, front / rear | 1.72 / 1.46 | [M] |
| Lower edge of the skirt | 0.66 | [M] |
| Track on the ground | **3.91** (154 in) | [S] |
| Middle of track to middle of track | **2.44** (96 in) | [S] |
| Track width, pitch | **0.533** (21 in), **0.152** (6 in) | [S] |
| Links | **84** left, **82** right | [S] |
| Road wheels | 6 a side, double, rubber tyre, **0.61** across | number [S] inetres; size (g), fits [M] |
| Return rollers | 2 a side | [S] inetres |
| Weight, road speed | 22.9 t (M2), 30 t (M2A2); 66 km/h | (g) |
| Gun | 25 mm M242; barrel outside the rotor 1.37 long, 0.06 thick | [M] |
| TOW | 2 tubes in one box on the turret's left | [S] |

Method: camera of the Reforger picture solved from 23 points with the published track contact, width and wheel height as the scale; mean error under 2 px, 1 px = 0.7 cm. Trust ±0.05 on the side plate and nose, ±0.10 on the deck, ±0.15 on the turret.

### Running gear

| Part | y | z of the axle | Size |
|---|---|---|---|
| Sprocket, **front** | -2.65 | 0.72 | 0.58 over the track [C] |
| Road wheels 1 to 6 | **-1.96, -1.23, -0.45, 0.50, 1.24, 1.96** | 0.345 | 0.61, double; disc 0.03 behind the tyre, ring of bolts |
| Idler, **rear** | 2.75 | 0.60 | 0.58 [C] |
| Return rollers | -1.0, 1.1 (g) | 0.90 (g) | 0.15 (g), behind the skirt |

Check: these circles need a belt of 12.79 m; 84 x 0.152 = 12.80 [C]. Track outer edge at x = ±1.486, inner at ±0.953; the skirt stands 0.11 outside the track. Link: single pin, rubber pad in the middle, guide horn between the twin wheels. Shock absorbers on wheels 1, 2, 3 and 6 [S].

## Hull in coordinates [M]

**Side plate**, flat, upright, at x = ±1.60; outline (y, z), going round:
(-3.00, 1.12) nose · (-1.88, 1.72) top front · (0.87, 1.71) · (1.29, 1.46) step · (2.96, 1.44) top rear · (3.10, 1.05) · (2.92, 0.66) · (2.65, 0.60) · (-2.55, 0.66) · (-2.90, 1.00).
Hinge line at z = 1.10 over the whole length; ten pairs of hinges at uneven distances, each 0.05 x 0.12; the lower part is the skirt and swings up. Round bolt heads in a row at z = 1.50. Plate 0.03 thick, edges rounded.

| Plate | from (x; y, z) | to (x; y, z) |
|---|---|---|
| Glacis, full width | ±1.45; -1.60, 1.90 | ±1.55; -2.95, 1.25 |
| Nose edge with the tube across it, 0.10 thick | | ±1.55; -3.00, 1.11 |
| Lower nose, leaning back underneath | ±0.95; -2.95, 1.08 | ±0.95; -2.60, 0.48 |
| Floor | ±0.95; -2.60, 0.46 | ±0.95; 2.95, 0.46 |
| Lean-in above the front side | ±1.60; z 1.72 | ±1.20; z 1.92 |
| Roof | ±1.20; -1.60, 1.92 | ±1.20; 3.05, 1.92 (g) |
| Lean-in above the rear side | ±1.60; z 1.46 | ±1.20; z 1.92 |
| Rear with ramp | y = 3.10, leaning 5° (g) | ramp 1.5 wide, 1.3 high (g) |

**On the front**: louvre field left and right, 0.85 wide, 0.75 long up the slope, 6 to 7 slats; the one on the vehicle's right is the engine's. Headlight boxes at x = ±1.09, y = -2.78, z = 1.31: two lamps side by side, a wedge-shaped roof over them. Driver's hatch on the **left**, x = 0.55, y = -1.38, z = 1.95: it lifts and swings; lid 0.75 across with three periscopes. Flaps in front of the tracks, 0.50 wide, 0.22 high, at z = 0.99. Towing eyes at x = ±0.45, z = 0.96. Round drum housings of the final drives beside the nose, 0.50 across.
**On the roof and back** (g): round hatch over the troops, aerial bases on the turret rear, tool rack and tow cable on the right, rolled nets and packs on both rear sides, water cans beside the ramp, two boxes of 0.4 x 0.5 x 0.9 beside the ramp. Exhaust grille on the right of the deck, in front of the turret.

## Turret [M, ±0.15]

Ring middle at **x = -0.25, y = 0.35**. Body low and many-sided, like a cut stone: in plan a hexagon 2.1 wide, from y = -0.75 (front, at the rotor) to 1.75 (stowage at the rear), lower edge z = 2.12, widest at z = 2.25, roof z = 2.75 over the hatches, falling to about 2.50 over the rotor. Side walls lean in by 30°, the lower part is undercut and always in shadow. Ring collar at z = 1.95 to 2.12.

- **Rotor**: an egg 0.45 high and 0.55 wide at x = -0.25, y = -0.75, z = 2.38. Barrel axis at z = 2.38; muzzle at y = -2.15, with a slim flash hider of 0.18. Beside it, on its right, the short opening of the coaxial machine gun.
- **Smoke dischargers**: two blocks of four tubes, 0.07 across, on the left and right front corners, z = 2.15, fanning outwards.
- **Missile box**: on the left wall, 0.35 x 0.55 x 1.3 (g). Stowed it hangs upright and flat against the wall; to fire it swings up and out until its two tubes lie level, its middle at x = 1.0, z = 2.6.
- **Sight box** of gunner and commander: 0.55 x 0.45, 0.35 high, in front of the right hatch, with doors that stand open upwards; blue-grey glass.
- **Two hatches**, commander right, gunner left, 0.55 across; lids stand upright behind the men. Ring of periscopes round each.
- Two whip aerials of 2.8 m, bent back by the wind, with a small pennant.

## M2A2: what to add [W]
Steel plates 32 mm thick on the sides (they cover the firing ports) and on nose and turret; **no tube across the nose** (the trim vane is gone); a **half-round stowage shield** round the rear of the turret; grid of bolts for reactive tiles, which came later and sit as 0.3 m bricks on the side. Width 3.28, all silhouettes 0.05 fatter.

## What moves
- Speed 66 km/h on roads, 30 to 40 across country (g). Torsion bars, each wheel for itself: long soft travel of about 0.35 (g). Nose dips 2 to 3° on braking.
- Turret all round, **60° a second**; gun **+59° to -9°**; missile box +29° to -19°, 15° a second [S].
- Ramp at the rear: hinged at its lower edge, falls in 2 to 3 s (g) to a slope of about 15°; a door in it for getting out unseen [S].
- Tracks of both sides, wheels, sprocket, idler; louvres fixed.

## Firing
25 mm: bursts of 3 to 5 rounds, single shots or 200 a minute (g); small sharp flash, pale smoke, cases thrown out forward from the rotor; the barrel jumps back 0.02. Tracers red. TOW: box up (3 s), white puff to the front *and* rear, missile drops a little, then climbs with a thin wire behind it; the vehicle stands still. Reload through the roof hatch behind the turret, about a minute (g).

## Wrecked
Burns bright: the hull is aluminium. The roof and the sides sink in and melt to silver-grey tongues; what stays is the steel of turret, wheels and tracks, a low heap with the turret lying skewed in the middle (g). When only hit: ramp down, hatches open, thick black smoke from the turret, skirt plates hanging by one hinge.

## The squad of three

The vehicle has a crew of three (commander, gunner, driver) and six dismounts, seven in later types [S]. Beside it stand or run **three**: a leader with a rifle, a man with the light machine gun, a man with a rifle and a tube on his back.

| | 1985 to 1991, woodland or desert |
|---|---|
| Helmet | **PASGT**, introduced from 1981 [S]: laminated, brim over the eyes, flares down over the ears and neck. 0.28 long, 0.24 wide, 0.17 high (g). Cloth cover in the pattern of the suit, green elastic band round it |
| Vest | PASGT: sleeveless, collar 0.06 high, padded shoulders, reaches the waist, pattern as the suit (g). Over it webbing in plain green with two pouches in front, canteen and a small pack behind |
| Suit | woodland: 40 % green, 30 % brown, 20 % light khaki, 10 % black, large soft patches; or six-colour desert |
| Rifle | **M16A2**: 1.006 long, black, triangular sight on the barrel, carrying handle, curved magazine of 30 (g) |
| Machine gun | M249: 1.04 long, belt box below, two-leg stand (g) |
| Tube | AT4: 1.02 long, 0.10 across, olive, yellow or black band (g) |
| Vehicle crew | fibre helmet with built-in earphones and a boom at the mouth, as both men in the picture; suit in woodland |

**Dismounting**: squad leader gives the word with the side to go to; the driver drops the ramp, that is the signal; they go out in two files, left and right, by the ramp or singly through the door [S]. For the animation: vehicle stops, ramp falls, one man runs out every 0.7 s, three to five steps, kneels at 4 to 6 m facing outwards, rifle up. Mounting: the same backwards, last man walking backwards.
Height of a man with helmet 1.85; the top edge of the side plate comes to his eyes, the turret roof is a metre above his head.

## Other nations

| | **Russia: BMP-2** | **Germany: Marder 1A3** |
|---|---|---|
| Length, width, height | 6.73, 3.15, 2.45 [S] | 6.88, 3.38, 3.02 (Bundeswehr: 3.23 over the sight) [S] |
| Track on the ground, width; gauge | 3.60, 0.30; 2.55 [S] | 3.90, 0.45 [S]; 2.62 (g) |
| Links; ground clearance | 85 (g); 0.42 [S] | 91 [S]; 0.44 [S] |
| Wheels | 6 small ones, 0.63 across (g), sprocket in front, idler behind, three return rollers | 6, 0.64 (g), sprocket in front, three return rollers |
| Hull | **Flat as a boat**: sharp nose, ribbed glacis at 80° from upright with one big lid, sides 1.5 high, roof falls towards the rear; two **rear doors** that bulge (they hold fuel), no ramp | Tall and heavy: steep straight glacis, upright sides with bolted boxes; side skirts of five plates; **ramp** at the rear, hinged below |
| Turret | Low flat cone of 2.3 across, in the middle, with two hatches side by side; 30 mm 2A42, thin barrel 1.7 outside (g); missile tube on a post on the roof | Small turret in front of the middle, with the **20 mm gun lying free on top** of it in a cradle; on the A3 boxes round it [S]; MILAN tube on the right hatch |
| Gun limits | +74° to -5° (g) | +65° to -17°, 60° a second [S] |
| Crew, squad | 3 + 7 [W] | 3 + 6 (g) |
| Squad's gear | steel helmet SSh-68, smooth bowl; plain khaki or sun-bleached suit; AK-74 with brown magazine, RPG-7 (g) | helmet of 1990s kevlar shape with cover, **Flecktarn** of five colours in small spots, G3 or G36 (g) |
| Paint | one dark green (values: Mobile-SAM.md, Kub's rocket; Rocket-Artillery.md, Ural); white numbers of three digits on the turret | bronze green, leather brown, tar black in large patches; small black and white iron cross on the sides |
| Leaves by | the two rear doors, and the four roof hatches | the ramp |

The **Puma** would be newer, but it is a box full of bolted tiles and reads badly at the size of a counter. The Marder's gun on top of its turret is seen at once.

## Colours

Measured with `pictures.py measure` in the Reforger picture (overcast, no shadow), linear RGB, median and 90 % value:

| What | Median | 90 % |
|---|---|---|
| Side plate | 0.135 0.153 0.136 | 0.171 0.193 0.173 |
| Skirt | 0.139 0.157 0.137 | 0.174 0.195 0.173 |
| Turret, upper faces against the sky | 0.406 0.446 0.453 | 0.608 0.644 0.649 |
| Nose, in shade | 0.106 0.109 0.095 | 0.346 0.378 0.363 |

The hue is a grey-green, 0.88 : 1 : 0.88; a white sky makes it greyer than the paint. Paint after the standard, sRGB from two colour tables [S], turned to linear [C]:

| Paint | sRGB | Linear |
|---|---|---|
| Green 383, FS 34094 | #4E5444 | 0.076 0.089 0.058 |
| Brown 383, FS 30051 | #594D45 | 0.100 0.074 0.060 |
| Black, FS 37030 | #363738 | 0.037 0.038 0.040 |
| Tan 686A, FS 33446 (Desert Storm) | #B49D80 | 0.456 0.337 0.216 |
| RAL 6031 bronze green | #485746 | 0.065 0.095 0.061 |
| RAL 8027 leather brown | #504938 | 0.080 0.067 0.040 |
| RAL 9021 tar black | #01050E (too dark for a dusty vehicle: use 0.02) | 0.000 0.002 0.004 |

Markings: NATO practice, black and small; unit code on nose and rear in black letters 0.08 high, black five-pointed star 0.25 on the side (g); in the Gulf a black V turned sideways, 0.6 high, on skirts and turret (g). A coloured pennant on the aerial shows the company (picture).

## Sources
[afvdatabase, M2](https://afvdatabase.com/usa/m2bradley.html) and [M3](https://afvdatabase.com/usa/m3bradley.html) · [inetres, M2](https://www.inetres.com/gp/military/cv/inf/M2.html) and [BMP-2](https://www.inetres.com/gp/military/cv/inf/BMP-2.html) · [Army lesson OD1609, turret](https://armyordnance.tpub.com/Od1609/Equipment-Data-15.htm) · [weaponsystems.net, BMP-2](https://weaponsystems.net/system/329-BMP-2) and [Marder](https://weaponsystems.net/system/753-Marder) · [Bundeswehr, Marder](https://www.bundeswehr.de/de/ausruestung-technik-bundeswehr/landsysteme-bundeswehr/schuetzenpanzer-marder) · [FM 7-7, dismounting](https://www.globalsecurity.org/military/library/policy/army/fm/7-7/appg2.htm) · [Wikipedia, PASGT](https://en.wikipedia.org/wiki/Personnel_Armor_System_for_Ground_Troops) · colours: [w3schools FS 595](https://w3schools.com/colors/colors_fs595.asp), [diotti RAL](https://www.diotti.com/de/colori-ral2) · all [S]. Wikipedia: M2 Bradley, BMP-2, Marder (infantry fighting vehicle) [W].

## Not found, and hosts wanted
- Rear, ramp, roof and left side of the Bradley: all (g). Size of the ramp, of the missile box and of the rollers.
- No picture of the squad, and no published measure of helmet and vest. Wanted: `man.fas.org` (PASGT page), `armyordnance.tpub.com` (turret drawings of lesson OD1609), `afvdatabase.com` (photographs from all sides, free of rights as the US Army's).
- Turret ring of BMP-2 and Marder; wheel sizes. Wanted: `weaponsystems.net`, `army-guide.com`, `bundeswehr.de`.
