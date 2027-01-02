# Reference sheet: Modern Armor (M1A1 Abrams; Leopard 2A6, T-90A, Challenger 2, Leclerc, Type 99)

Axes: **x to the tank's left, y to its rear, z up, metres; origin on the ground, in the middle of the track on the ground, x = 0 in the middle of the hull. The front looks towards -y.**
Marks: **[W]** read in Wikipedia or Commons, **[S]** excerpt of a web search (page not opened), **[D]** measured here in a drawing by a third hand, **[M]** measured in a photograph (none here), **[C]** calculated from published figures, **(g)** general knowledge without a source.

> **State on 2 January 2027:** one picture could be fetched, a **true side elevation in colour**, a drawing (section "Measured side elevation"). Commons refused the rest. So everything that shows **from the side** is measured now **[D]** and replaces the older (g) values below where they differ; everything that shows **in plan or from the front** (cheeks, width of the turret, roof) is still (g), ±0.2. Do not detail the turret's plan before a view from above is there.

## Which one, and why

**Generic and America: M1A1 Abrams, 1986 to 1992, desert tan, without later additions.**
- Its data sheet is published to the inch: track, links, wheels, turret ring, height of the gun (afvdatabase, inetres, FAS). For the Leopard 2A6 makers and ministries give length, width and height only.
- Pictures of it are works of the US Army and Marines and free: Commons has at least 300 in the category "M1A1 Abrams" alone, with drawings (`M1A1 Abrams.svg`, `M1 Abrams diagram num.svg`) and two silhouettes to scale. The Leopard has fewer, and most of those show other types.
- About 5,000 M1A1 were built [W]; it is the tank of 1991 that everybody has seen. M1A1, not M1A2: no second sight tower on the left, so a cleaner roof.
- **Germany: Leopard 2A6.** Its pointed wedge turret and very long gun make it the strongest contrast.

## Usually drawn wrong

1. **Low and very wide**: 3.66 wide and only 2.38 to the turret roof. Half as high again is the commonest error.
2. **The glacis is almost flat**, 82 to 83° from upright [S, from a game's data sheet]: from the side the front is a thin wedge, not a slope.
3. **The turret is as big as half the hull**: it covers the width almost to the skirts and reaches from over the second wheel to over the last. It is a slab with slanting cheeks, longer than wide.
4. **The gun sits in the middle of the height** of the turret, axis 1.89 above the ground.
5. **Seven** road wheels; the T-90, Challenger, Leclerc and Type 99 have six. Of the two return rollers nothing is seen.
6. Skirts cover the upper half of the wheels; the **rearmost panel is cut out round the sprocket** (g).
7. Sprocket **behind**, idler in front (true for all six tanks here) [S], [W].
8. The Leopard's wedge: two hollow arrow heads left and right of the gun, pointed in plan *and* seen from the side; flat inner faces along the barrel. Leopard 2A4 and older have **upright** flat fronts [W].

## Pictures to fetch first

Nothing below was looked at; titles come from the category lists. `pictures.py get "File:<title>" /root/refs/modern-armor 960`. For drawings (.svg) ask for a width **below** their own size (the first is 990 px wide): otherwise the tool takes a path that is answered with a wait of 600 seconds.

| View wanted | File |
|---|---|
| Drawing | `M1A1 Abrams.svg`; `M1 Abrams diagram num.svg` (numbered parts); `MBT silhouettes.svg` (several tanks to one scale, by its title) |
| Silhouette, side and front | `M1 Abrams vs FMBT silhouette comparison flank.png`, `… front.png` |
| Front quarter | `Left front view M1A1 Abrams Main Battle Tank at U.S. Army Armor Center, USAARMC DA-SC-94-01698.jpg` |
| Front | `M1A1 abrams front.jpg` |
| From above, firing | `M1 Abrams turret fire above.jpg` (Sgt. Alex C. Sauceda, public domain) |
| Wreck | `Destroyed M1A1 Abrams.jpg` (605 px: ask for 500) |
| Crew | `3rd ID M1A1 Abrams TC and Gunner 2008.jpg`; `M1 Crew Outfit.png` |
| Leopard 2 | `Leo2A6M li.jpg` (left side, powidl, public domain); `GermanLeopardIITankgraphic1.jpg` (US Army drawing); `Keilpanzerung Leopard 2A5.jpg` (the wedge taken off, Sonaz, CC BY-SA 3.0) |
| T-90A | `T-90A - Engineering Technologies 2012 -01.jpg` and following; `T-90A front Army-2016.jpg`; `Shtora-1 on the Russian T-90.jpg` |
| Challenger 2, Leclerc, Type 99 | their lists were never reached: `article "Challenger 2"`, `article "Leclerc tank"`, `article "Type 99 tank"` |

# M1A1 Abrams

## Dimensions

| What | Metres | Source |
|---|---|---|
| Length, gun forward | **9.83** (387 in, 32.25 ft) | [S] FAS, inetres |
| Length of hull | **7.92** (311.7 in) | [S] afvdatabase |
| Width over the skirts | **3.66** (144 in) | [S] |
| Height, turret roof | **2.375** (93.5 in) | [S] |
| Height over the .50 machine gun | 2.885 (113.6 in) | [S] |
| Axis of the gun above the ground | **1.89** (74.5 in) | [S] |
| Ground clearance | 0.43 (17 in); others 0.48 | [S] |
| Turret ring | 2.16 (85 in) | [S] |
| Track on the ground | **4.575** (180.1 in) | [S], [S DTIC 180.2] |
| Middle of track to middle of track | **2.845** (112 in) | [S] |
| Track width; pitch; links | **0.635** (25 in); **0.194** (7.625 in); **78** a side | [S] |
| Road wheels | **7** a side, double, 0.635 (25 in) | number [S]; size (g) |
| Return rollers | 2 a side | [S] globalsecurity |
| Gun M256 | 120 mm, tube **5.30**, with breech 5.593; recoil **0.305** | [S] |
| Weight, crew, speed | 57 t (g), 4 [S], 67 km/h (g) | |

### Running gear

| Part | y | z | Size |
|---|---|---|---|
| Idler, front | -3.20 | 0.72 | 0.68 over the track; like a road wheel without the gap |
| Road wheels | **-2.29, -1.525, -0.76, 0, 0.76, 1.525, 2.29** (even spacing assumed; the gap behind the first is a little wider (g)) | 0.37 | 0.635; flat dish, eight or so bolts, hub cap with oil glass |
| Sprocket, rear, 11 teeth (g) | 3.20 | 0.72 | 0.68; a ring with a large open hole in the middle |

The places of idler and sprocket are [C]: a belt round these circles is 15.1 m, and 78 x 0.194 = 15.1. Track from x = **1.105 to 1.74**. Shoes: two rubber blocks side by side, chevron (T156) or eight-sided (T158) (g), end connectors outside, one guide horn in the middle. Rubber black-grey, connectors bright.

## Measured side elevation [D]

`/root/refs/modern-armor/M1A1_Abrams.jpg` (960 x 742): [M1A1 Abrams.svg](https://commons.wikimedia.org/wiki/File:M1A1_Abrams.svg), charner1963, CC0. Right side, gun to the right, a Marine tank in tan. Scale: length with gun 9.83 = 924 px gives 94.1 px/m, hull 7.92 = 749 px gives 94.6, track on the ground 4.575 = 437 px gives 95.6: **94.5 along**; upwards the roof fits at 97.7, so 98 is used. It is a drawing by an amateur, but the three lengths agree within 2 %. Heights good to ±0.04, lengths to ±0.05.

**What it corrects:**
- **The wheels are not evenly spaced.** The first stands alone: gap 0.95, all others 0.73.
- **The engine deck is a raised box**, 0.18 above the side decks, not 0.10: z 1.71.
- The **bore evacuator is fat**: 0.36 across, 0.64 long, twice the barrel, tapered at both ends like a barrel for wine.
- The sprocket stands higher (z 0.88) than the older table says.
- The turret's underside is not level: it **rises to the rear**, so there is a wedge of shadow over the engine deck.

| Running gear | y | z | Size |
|---|---|---|---|
| Road wheels, 1 to 7 | **-2.31, -1.36, -0.60, +0.13, +0.85, +1.57, +2.31** | 0.41 | 0.62 with rubber, 11 bolts on a ring of 0.28, oil glass with a black cap |
| Sprocket | +3.18 | **0.88** | 0.70 over the teeth; ring of 12 bolts, four long slots near the rim |
| Idler, hidden by the skirt | -3.24 (g) | 0.88 (g) | 0.64 |
| Support arms | a round pivot 0.20 across 0.35 behind each wheel, except the first, whose pivot lies behind too with a big round shock absorber 0.35 at y -1.85 | 0.58 | |
| Track, lower run | straight from y -2.31 to +2.31, then straight up to the sprocket (27°) and to the idler (35°) | | guide horns 0.13 high stand up between the wheels, one each 0.19 |

| Hull, outline going round | y | z |
|---|---|---|
| Nose, foremost | **-3.94** | 1.22 |
| Lower nose | -3.64 | 0.89 |
| Nose, upper bend | -3.45 | 1.40 |
| Glacis meets the driver's place | -2.29 | 1.42 |
| Deck in front of the turret | -1.65 | 1.52 |
| Side deck under the turret | -0.5 to +1.20 | 1.53 |
| Ramp up to the engine deck | +1.20 to **+2.29** | 1.53 to 1.71 |
| Engine deck | +2.29 to +3.95 | **1.71** |
| Rear plate | +3.95 to +3.99 | 1.71 to **0.99** |
| Towing eye | +3.65 | 0.78 |

**Skirts**: z **0.69 to 1.35**, front end cut on a slant from (y -3.67, z 1.20) to (-3.05, 0.69). Joints at y **-1.78** (stepped, with three hinges: behind it the heavy armoured ones), **-0.81, -0.26, +0.45, +1.20, +2.65**. The last panel ends in a quarter-round cut for the sprocket: from (y 2.72, z 0.69) up to (2.95, 1.13), level to 3.72. Lifting handles at y +1.1 and -0.3 on the upper edge.

| Turret, outline going round | y | z |
|---|---|---|
| Nose of the mantlet | **-2.46** | 1.93 |
| Upper edge of the front | -2.26 | 2.23 |
| Roof, highest | -0.9 to +2.1 | 2.37, falling to the front in one straight slope |
| Rear wall, upper edge | +2.15 | 2.32 |
| Rear wall, lower edge, drawn in | +1.92 | 1.75 |
| Underside | +1.92 / 0.0 / -1.75 | 1.75 / 1.60 / 1.59 |
| Cheek's seam on the side | from (-1.37, 2.21) to (-1.54, 1.62) | |
| Basket | +2.15 to **+2.73** | 1.89 to 2.27 |

| On the turret | y | z |
|---|---|---|
| Gunner's sight box | -0.49 to -1.06 | 2.33 to **2.53**, rear side slanted |
| Commander's cupola | +0.67 to +0.03 | 2.39 to 2.59, blue glass blocks |
| Heavy machine gun | receiver +0.2, muzzle **-1.69** | axis 2.83 |
| Smoke tubes | -0.40 to -0.80, tilted 35° forward | 1.97 to 2.33 |
| Stowage boxes | three, from +1.85 to -0.25, 0.50, 0.50 and 0.85 long | 1.85 to 2.28 |
| Tow cable | a flat sagging line from +1.6 to -0.65 | 1.92 to 1.72 |
| Wind sensor mast | +2.34 | 2.32 to **2.98** |
| Box on the side wall | -0.60 to -1.15 | 1.63 to 2.00 |

| Gun, axis z 1.93 [D], 1.89 [S] | y | across |
|---|---|---|
| Root, thick sleeve | -2.5 to -3.20 | 0.22, with a collar 0.27 at -3.0 |
| **Bore evacuator** | **-3.25 to -3.93** | 0.36 in the middle, 0.24 at the ends |
| Front tube | -3.93 to -5.79 | 0.17 |
| Collar and mirror block | -5.50 to -5.70 | collar 0.21, block 0.08 high on top |

## Hull in corner points (g, ±0.1): older, use the measured table where both speak

| Part | Points |
|---|---|
| **Front edge** | y = -3.87, z = 1.02 to 1.10, x ±1.74; a beak |
| **Glacis** | from y = -3.87, z = 1.10 up to y = -1.55, z = 1.38 (7° rise) |
| **Lower nose** | from y = -3.87, z = 1.02 back to y = -3.15, z = 0.46, x ±1.08 |
| Floor | z = 0.45, x ±1.08, y = -3.15 to 3.5 |
| Deck | z = 1.40, x ±1.74, y = -1.55 to 1.9 |
| **Engine deck** | z = 1.50, y = 1.9 to 3.95, flat, with long grilles across |
| **Rear** | y = 4.05 at the top, leaning forward to 3.85 at z = 0.70; a full-width **louvred grille**, the middle part is the exhaust: 1.2 wide, 0.5 high |
| Hull sides over the tracks | upright, x ±1.74, z 1.05 to 1.40 |
| **Skirts** | seven panels a side, outer face x = **±1.83**, z = 0.62 to 1.32; the first two or three 0.07 thick, the others 0.02; the last with a round cut for the sprocket |
| Mud flaps | rubber, in front and behind |

On the glacis: **driver's hatch in the middle** at y = -2.0, x ±0.45, three periscopes looking forward, the lid swings to the right; lamps in round-topped guards at x = ±1.35; towing lugs on the lower nose; tow cable along the left side. Fuel caps left and right of the driver.

## Turret in corner points (g, ±0.2)
Axis of turning at x = 0, y = -0.25. Lower edge z = 1.50, roof z = 2.375 (2.30 in front).

| Corner, in plan at mid height | x | y |
|---|---|---|
| Gun slot, both sides | ±0.45 | -2.10 |
| Cheek, outer front | ±1.55 | -1.35 |
| Side, widest | ±1.72 | -0.60 |
| Side, rear | ±1.60 | 2.45 |
| Bustle, rear wall | ±1.55 | 2.60 |
| Basket behind it | ±1.45 | 2.60 to 3.10 |

- **Cheeks** lean back by 30° or so and run in a slant to the widest point: two big plain faces. Under them a second face cuts back to the ring, so the lower front is in deep shadow.
- Side walls lean in by 10 to 15°; on them long **stowage boxes** and rails for packs, so the plain wall is hardly seen.
- **Mantlet**: a broad flat shield 0.9 wide, 0.6 high, y = -2.25; coaxial machine gun hole on its right, gunner's auxiliary sight.
- **Gun**: axis z = 1.89; muzzle at **y = -5.77** [C], 3.5 m free in front of the shield; sleeve 0.19 thick, tapering to 0.16; bore evacuator, a smooth swelling 0.28 across and 0.75 long, a little in front of the middle; small mirror block on the muzzle. No muzzle brake.
- **Smoke launchers** M250: six short tubes in two rows on each side wall [W], at y = -0.9, fanned forward. Marines: eight.
- **Roof**: gunner's sight, a box 0.60 x 0.55 x 0.33 with two doors, in front on the **right**; behind it the **commander's round cupola** with the .50 on a ring (top 2.885); **loader's hatch** on the left with an M240 on a skate rail; two or three flat **blow-off panels** 1.0 x 0.8 on the bustle; thin mast of the wind sensor in the middle of the rear; two aerials at the rear corners.
- Basket of tube and mesh full of packs, rolled nets, water cans, MRE cartons.

## What moves
- Turret all round in **9 s**, 40° a second [S]; gun **+20° to -10°**, 25° a second [S]. The gun is steadied: while driving the barrel stands still in the air and the hull works under it. Show this.
- Each wheel on its own torsion bar, long travel (0.38 (g)); shock absorbers on wheels 1, 2 and 7 [S]. Nose lifts 1 to 2° on starting, which is quick and nearly silent: a turbine whine; hot air shimmers behind the grille, no smoke.
- Firing: hull rocks back 1.5°, tube runs back **0.305** in 0.05 s, out in 0.4 s (g). White-orange ball 3 to 4 m, ring of dust on the ground, grey cloud; case base drops inside. A loader feeds it: **6 s** a round [S, from a game's page; (g) agrees].
- Screen: smoke from the exhaust in a long low white bank [W], or a fan of white bursts 30 m ahead from the tubes [W].

## Wrecked
The magazine sits in the bustle behind blow-off panels [W]: when it burns, **two white jets stand upright out of the turret's rear roof** for a minute, and the tank stays in one piece. Later: turret rear black and sagged, grille burnt out, skirts hanging, one track off, barrel level or drooping; soot over tan. The turret does **not** fly off: that is the picture of the T-72 family, whose rounds lie in a ring under it, so the **T-90A and Type 99 throw their turret** and leave a ring of flame (g).

## Crew
Four: driver; commander right, gunner below him, loader left [S]. Seen: commander to the chest behind his gun, loader the same on the left, driver's head under the gun. Dress: crewman's helmet (CVC) with built-in earphones and a boom at the mouth, goggles on top, one-piece green or tan suit, pistol holster under the arm; the driver drives lying back.

## Paint and markings
- Works: NATO three colours, black, green, brown; for Desert Storm hastily **plain tan**; Iraq War tan 686A; since about 2017 often plain green 383 [W]. Replaced wheels and skirts stay in the other colour [W]: **one green wheel on a tan tank is true and lively.**
- Values, sRGB [S] and linear [C]: tan FS 33446 #B49D80 = 0.456 0.337 0.216; green FS 34094 #4E5444 = 0.076 0.089 0.058; brown FS 30051 #594D45 = 0.100 0.074 0.060; black FS 37030 #363738 = 0.037 0.038 0.040. Dusty horizontal faces 15 % lighter.
- Black chevron 0.6 high on skirts and turret sides and a bright cloth panel on the roof in 1991; unit code in small black letters on nose and rear; a name on the bore evacuator or barrel (g).

# The other nations

The hulls lie within 1.5 m of each other in length. What tells them apart from above is the **turret's plan**, the **length of the gun** and what stands on the rear.

| | **Germany: Leopard 2A6** | **Russia: T-90A** | **England: Challenger 2** | **France: Leclerc** | **China: Type 99** |
|---|---|---|---|---|---|
| Length, gun forward / hull | **10.97** / 7.69 to 7.72 [S] | **9.53** / 6.86 [S] | 11.5 (g) (sources 11.3 to 13.5) / **8.33** [S] | **9.87** / 6.88 [S] | 11.0 / 7.6 [S] (others 7.0) |
| Width | 3.76 [S] | 3.78 with skirts [S] | 3.52; with extra armour 4.2 (g) | 3.71 with side armour, 3.60, hull 3.43 [S] | 3.7 (3.4, 3.5) [S] |
| Turret roof; highest | 2.64; sight 3.03 (g) | **2.23** [S] | 2.49 [S] | 2.53 [S] | 2.35 [S] |
| Ground clearance | 0.54 front, 0.49 rear [S] | 0.47 to 0.49 [S] | 0.50 [S] | 0.50 [S] | 0.50 (99A2) [S] |
| Track on the ground | 4.95 [S] | 4.27 [S] | 4.79 [S] | 4.32 [S] | 4.30 (99A2) [S] |
| Track width; gauge | 0.635 [S]; 2.79 (g) | 0.58 [S]; 2.79 [S] | 0.65; 2.785 [S] | 0.64 [S]; 2.75 (g) | 0.58 (g) |
| Links; pitch | 82; 0.184 (g) | 81; 0.164 (g) | | | |
| Wheels | **7**, 0.70 (g); four rollers | **6**, 0.75 (g), big flat discs close together; three rollers | **6**, 0.80 (g), wide gaps | **6**, 0.67 (g) | **6** [W], spoked look (g) |
| Gun | 120 mm **L/55, 6.6 long** [S] | 125 mm 2A46, sleeve with rings, evacuator in the middle | 120 mm L30, **rifled** [W], 6.6 (g) | 120 mm, 52 calibres [W] = 6.24 | 125 mm [W], like the T-90's |
| Up / down | +20 / -9 [S] | +14 / -6 [S] | +20 / -10 (g) | +20 / -8 [W] | (+14 / -5 (g)) |
| Loading | by hand, 6 s (g) | carousel, 7 to 8 s (g) | by hand, shell and charge apart [W], 7 s (g) | **machine, below 6 to 8 s** [W] | machine, 8 a minute [W] |
| Crew | 4 | **3** | 4 [W] | **3** (g) | **3**; driver in the middle [W] |

**Shapes, each from above and from the side** (g where no mark stands):

- **Leopard 2A6.** Hull: long flat glacis at 80°, driver on the right front; upright sides; heavy thick skirts over the first third [W], then thin ones with a wavy lower edge; two round fan grilles on the rear deck, a pair of exhaust gratings in the rear wall. Turret: **box 2.9 wide, 5 long, with upright sides and straight rear**; on its front two **wedges**, each coming to an upright edge 1.0 m in front of the old face and sloping back above and below like a ship's bow; smaller wedges along the first metre of the sides. Gun gap 0.7 wide between them. Commander's round sight (PERI) as a small tower behind his hatch, near the middle of the roof; gunner's sight box on the roof in front on the right. Eight smoke tubes each side at the rear. The barrel reaches **3.25 beyond the hull** [C].
- **T-90A.** Hull low, nose a wide wedge covered with **square bricks of reactive armour**; V-shaped splash board in front of the driver, who sits in the middle; three square armour plates on each front skirt; on the rear deck's end **two fuel drums** across and an unditching log. Turret: small, **flat and angular (welded)** [S], in plan a blunt arrow: wedge-shaped Kontakt-5 blocks left and right of the gun; in the gap beside the barrel the two lamps of **Shtora, "red eyes"** 0.35 square; twelve smoke tubes [S] in fans on the sides; open-topped boxes round the back; commander's machine gun above the hatch. All of it ends 1.3 above the deck of the hull: half as tall a turret as the Western ones.
- **Challenger 2.** Hull long, glacis steeper than the others, driver in the middle; square skirts to the end. Turret: **long, smooth, sloping front** in one sweep from the gun to the roof, no wedges, sides flat and leaning in, large bustle with air-conditioning box and baskets; **box of the thermal sight (TOGS) sits on top of the gun's root**; five smoke tubes on each side [W]. Hydrogas units instead of torsion bars [W]. Two fuel drums behind may be shown.
- **Leclerc.** The shortest and neatest. Turret **broad, low, straight-edged, like stacked bricks**, with a bustle as long as its front part (22 rounds and their machine lie in it [W]); mantlet narrow; gunner's sight box in front on the right, commander's tall round sight on the left; smoke tubes sunk in the rear roof corners. Front skirts are thick boxes, three each side. The 12.7 mm beside the gun [W].
- **Type 99.** T-72-like hull, longer and higher behind, with six wheels. Turret: welded, boxy [W]; on the front **arrow-shaped modules** [S] like a small Leopard 2A5; racks all round the rear; **box of the laser dazzler (JD-3)** on a turntable behind the commander's hatch [W], on the right-hand side; laser warner; twelve 81 mm smoke tubes [W].

**Paint**

| | Scheme | Marks |
|---|---|---|
| Germany | bronze green RAL 6031 #485746 = 0.065 0.095 0.061, leather brown RAL 8027 #504938 = 0.080 0.067 0.040, tar black RAL 9021 (use 0.02) [S] | small black cross with white corners on the turret sides; number plate "Y-…" |
| Russia | one dull dark green, or green with sand and black bands (g) | white three-digit number; guards badge |
| England | green with broad black bands; Iraq: light stone (g) | small flag, black chevron, number plate |
| France | green, brown, black; white tactical signs (g) | name of a battle on the side |
| China | small square "digital" patches of green, light green, brown, black; or yellow-sand with brown (g) | red star edged yellow with the characters 八一; white number |

## Sources
[afvdatabase, M1](https://afvdatabase.com/usa/m1abrams.html) · [inetres, M1](https://www.inetres.com/gp/military/cv/tank/M1.html) and [Leopard 2](https://www.inetres.com/gp/military/cv/tank/Leopard2.html) · [FAS, M1](https://man.fas.org/dod-101/sys/land/m1.htm) · [globalsecurity, M1](https://www.globalsecurity.org/military/systems/ground/m1-intro.htm) · [DTIC ADA508723, suspension](https://apps.dtic.mil/sti/pdfs/ADA508723.pdf) · [Wikipedia, M256](https://en.wikipedia.org/wiki/M256_(tank_gun)) · [KNDS, Leopard 2A6M](https://knds.com/en/products/leopard/leopard-2A6M) · [Canada, Leopard 2A4](https://www.canada.ca/en/army/services/equipment/vehicles/leopard-2a4-tank.html) · [ruwiki, Т-90](https://ru.ruwiki.ru/wiki/Т-90) · [weaponsystems.net, T-90](https://weaponsystems.net/system/838-T-90), [Leclerc](https://weaponsystems.net/system/310-Leclerc), [Challenger 2](https://weaponsystems.net/system/281-Challenger+2) · [army-guide, Challenger 2](http://www.army-guide.com/eng/product408.html), [Leclerc](http://www.army-guide.com/eng/product144.html), [Type 99A2](http://www.army-guide.com/eng/product5852.html) · [armyrecognition, Type 99A](https://www.armyrecognition.com/military-products/army/main-battle-tanks/main-battle-tanks/type-99a-99-a2-ztz-99a-main-battle-tank-china-11408171) · colours: [w3schools FS 595](https://w3schools.com/colors/colors_fs595.asp), [diotti RAL](https://www.diotti.com/de/colori-ral2), all [S]. Wikipedia: M1 Abrams, Leopard 2, T-90, Challenger 2, Leclerc tank, Type 99 tank [W].

## Not found, and hosts wanted
- **Every photograph.** So: no measured colour (the drawing's tan is 0.723 0.527 0.202, far too bright and yellow: keep the published one), no view from above or from the front.
- Published corner points or turret measures of any of the six; size and spacing of the road wheels.
- Wanted: `afvdatabase.com` (M1 page: armour table with angles, photographs all round, the US Army's and so free), `inetres.com` (drawings from US manuals), `man.fas.org` (Worldwide Equipment Guide 2001: T-90 in two views), `weaponsystems.net` and `army-guide.com` (wheels, tracks of Leclerc, Challenger 2, Type 99).
