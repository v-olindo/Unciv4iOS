# Reference sheet: Rocket Artillery (M270 MLRS; BM-21 Grad)

Pictures: `/root/refs/rocket-artillery/` (outside the repository; author, page and licence in the `.json` beside each).
Axes: **x to the vehicle's left, y to its rear, z up, metres; origin on the ground, for the M270 in the middle of the track on the ground, for the BM-21 midway between first and last axle. The front looks towards -y.** Both are symmetrical about x = 0 if nothing else is said.
Marks: **[W]** read in Wikipedia or Commons, **[S]** excerpt of a web search (page not opened), **[M]** measured here in a photograph, **[C]** calculated, **(g)** general knowledge without a source.

## Which one, and why

- **Generic and America: M270 MLRS, first version**, in the four-colour paint of the early 1980s. Its data sheet is published with track, rates of turning and elevation, and a public-domain photograph shows it from above at the front left with the loading truck beside it. Measured below.
- **Russia: BM-21 Grad on the Ural-375D.**
- **For the 1950s and 60s, the "Atomic era", the BM-21 fits best**: in service 1963, first fired in war in March 1969 [W]. The M270 came in 1983 (g). The BM-13 "Katyusha" on ZiS-6 or Studebaker belongs to 1941-45; after the war the same rails rode on the ZiS-151 [W]. Between them stood the **BM-14** of 1952: 16 tubes of 140 mm in two rows of 8 on the ZiS-151, from about 1958 on the ZIL-157 [W]; the Grad replaced it from 1963-64 [W].
- Advice: if one model must carry the whole era, take the **BM-21**. Forty round tubes in the open are worth more to the eye than a closed box, and China's Type 81 is its direct copy [W]. Keep the M270 for America and as the later look.

## Usually drawn wrong

1. **M270: the rockets are not seen.** In travel it is a flat-roofed shed behind a cab. Only when the box rises do twelve round covers show, two blocks of six (three across, two high).
2. M270: the box is **as wide as the vehicle** and 4 m long, but stands only 0.05 lower than the cab roof. One straight line from cab to tail.
3. M270: the wheels stand in **three pairs**, not evenly.
4. M270: the cab window is small; the windscreens lie under **three louvred steel shutters**, shut when it fires.
5. BM-21: **four rows of ten** tubes, 40 in all, wider than high; not 5 x 8, not a square.
6. BM-21: the tubes are **thin-walled and long**: 3 m by 0.13. They end behind the cab, not over the bonnet, and turn to the side to fire.
7. BM-21: the Ural is a **bonneted** truck with a long nose, flat wings with a lip standing out over the wheels, and three axles whose rear two stand close together.

## Pictures

| File in `/root/refs/rocket-artillery/` | View | What it teaches | Title, author, licence |
|---|---|---|---|
| `MLRS_system.jpg` | front left, from above; at the left a HEMTT truck and trailer with pods | Whole shape of the M270, roof of cab and box, shutters, lamps, wheel pairs, four-colour paint; **the pods from the front: twelve round covers each pair**; men for size. Measured | [MLRS-system.JPEG](https://commons.wikimedia.org/wiki/File:MLRS-system.JPEG), author unknown, US Department of Defense, public domain |
| `BM_21_Grad_on_Ural_375D_chassis_1_.jpg` | front left, eye height; tubes raised | Nose of the Ural, grille, wings, lamps, cab, mirrors, air intake, wheels, tubes from the front: ten across. Measured | [BM-21 Grad on Ural-375D chassis (1).jpg](https://commons.wikimedia.org/wiki/File:BM-21_Grad_on_Ural-375D_chassis_(1).jpg), Vitaly V. Kuzmin, CC BY-SA 4.0 |

Two pictures only: Commons and Wikipedia asked several times to come back later and the agreed number of returns was used up. **To fetch next** (`pictures.py get "File:<title>" /root/refs/rocket-artillery 960`, none was looked at): `IDF-M270-MLRS-Israel-60.jpg` (CC BY-SA 4.0) · `M270A1 Multiple Launch Rocket System South Dakota ANG.jpg` (public domain) · `MLRS firing on the ranges at Otterburn. MOD 45158572.jpg` (OGL) · `BM-21 - Opposing forces of the United States Armed Forces, 1987.JPEG` · `BM-21 Grad on Ural-375D chassis (SVU27).jpg` · `BM-21 Grad number scheme.jpg` (drawing of the tube numbers) · `BM 13 and BM 21 TBiU 7.jpg` · categories "M270 MLRS firing" (92 files), "BM-21 Grad firing", "BM-21 Grad (destroyed)".
Not seen in any picture here: either vehicle from the side or behind, the M270 with its box raised, the rear of the tubes.

# M270

## Dimensions

| What | Metres | Source |
|---|---|---|
| Length | **6.97** (274.5 in) | [S] afvdatabase; Wikipedia 6.86 |
| Width | **2.97** (117 in) | [S], [W] |
| Height, box down | **2.57 to 2.59** (102 in) | [S], [W] |
| Ground clearance | 0.43 | [S] |
| Track on the ground | **4.33** (170.5 in) | [S], [W] |
| Middle of track to middle of track | 2.44 (96 in) | [S] |
| Track width, pitch | 0.533 (21 in), 0.152 (6 in) | [S] |
| Links | **89** left, **88** right | [S] |
| Road wheels | 6 a side in three pairs [S], 0.61 double | size [M] |
| Weight, crew | 24.0 t; 3, all in the cab | [S] |
| Pod of six | **4.01 x 1.05 x 0.71** | [S] |
| Rocket M26 | 3.94 long, **0.227** across, 306 kg | [S] |
| Speed | 64 km/h | [S] |

Method: camera solved from 21 points with track contact, height and wheel size as the scale; mean error 1.5 px at 1 px = 1.6 cm. The length it gives, 7.0, was not put in: it agrees with the published 6.97. Trust ±0.07. Drawn back onto the picture, box, cab and wheels lie on their edges.

### Running gear

| Part | y | z | Size |
|---|---|---|---|
| Sprocket, front | -2.86 | 0.61 | 0.58 over the track |
| Road wheels | **-2.165, -1.465, -0.445, 0.38, 1.45, 2.165** | 0.345 | 0.61 |
| Idler, rear | 2.92 | 0.60 (g) | 0.58 |
| Return rollers | -1.6, -0.85, 0.69 | 0.73 | 0.20 [M] |

Belt of these circles: 13.5 m; 88 or 89 links make 13.4 to 13.6 [C]. Outer edge of the track x = ±1.486. The upper run is **seen** here, at z = 0.90 to 0.96, under a narrow guard: there is no skirt.

## Shape in coordinates [M]

| Part | Corner points |
|---|---|
| **Track guard / deck** | x ±1.485, from y = -3.28, z = 1.11 to y = 3.3, z = 0.95; 0.10 thick |
| **Nose** | tube across at y = -3.41, z = 1.19, x ±1.45, 0.10 thick; upright front plate above it to the lamps (x ±1.00, y = -3.49, z = 1.62); edge below the windscreens x ±1.30, y = -3.43, z = 1.71; under the tube the plate runs back to y = -2.9, z = 0.45 (g) |
| **Front slope with the windscreens** | from y = -3.43, z = 1.71 up to y = -3.01, z = 2.46 |
| **Cab roof** | x ±1.19, from y = -2.95, z = 2.50 to y = -1.70, z = 2.62 |
| **Cab side** | leans in: x = ±1.45 at z = 1.35, ±1.22 at z = 2.45; from y = -3.05 to -1.50 |
| **Engine housing behind the cab** | from y = -1.45 to -0.60, x ±1.25, top z = 2.05; on it on the left a slimmer box up to z = 2.45, pipes |
| **Launcher box** | x ±1.44, y = **-0.60 to 3.45**, top **z = 2.59**, lower edge z = 1.32 in front, 1.23 behind; a second, narrower bottom strip from y = 0.8 to 3.3 down to z = 1.03 |
| **Gap** between box and deck | dark, 0.15 to 0.30 high, turntable inside |

**Details.** Three windscreens, each under a steel shutter with five or six slats: the driver's on the left is the tallest (x 0.35 to 1.15, z 1.87 to 2.48). Cab door on each side, y = -3.05 to -2.15, with a small square window with rounded corners (0.40 x 0.35, z 2.10 to 2.45) and an oval-cornered pressed panel below it. Round hatch on the roof at x = -0.7, y = -2.4, lid 0.75 across. Lamps in pairs in sunk frames at both corners. Two flaps in front of the tracks. Roof of the box smooth, with four strips of welded seam; its sides plain, a row of bolts along the lower edge. Rear (g): folded hoists, ladder, tail lamps, jerrycans.
Front of the pod: six round covers 0.27 across in two rows of three, at a distance of 0.33, in a square frame of channel iron, dark green (picture, on the truck). They burst when the rocket goes.

## What moves, and firing
- Box: turns **194° to either side** of its rest at 5° a second, rises to **+60°** at 0.84° a second [S]: a full rise takes 70 s. For the game 4 s will do. Axis of turning at y = 1.9 (g), hinge of the rise at the rear lower edge, y = 3.1, z = 1.3 (g).
- Before firing the three shutters are shut; the vehicle stops; wheels 1, 5 and 6 are locked so that it does not rock [S].
- **Twelve rockets in less than a minute** [S], one every 4 to 5 s; the later guided ones 12 in 40 s [S]. Each: a yellow-white flame 3 to 4 m long behind, cover flies off in pieces, a dense white ball behind the box and a straight white trail. The vehicle vanishes in dust from behind.
- Reloading: **4 minutes** [S]. The crew does it alone: two arms slide out of the box by up to 4.67 and hoists lift the pod 2.54 [S]. The empty pod is left on the ground.
- Tracks and wheels as on the Bradley (Mechanized-Infantry.md).

## Wrecked
Tyres and pads burnt, so it stands 0.10 lower; the aluminium cab melted down to the seats; box torn open like a tin with the tubes splayed, or blown off and lying behind (g). Long fire with white jets while the motors burn off.

# BM-21 on Ural-375D

## Dimensions

| What | Metres | Source |
|---|---|---|
| Length, width, height in travel | **7.35; 2.40 (launcher sheet) or 2.69 (truck sheet); 3.09** (others 2.85) | [S] FAS, weaponsystems, CMH |
| Wheelbase | **3.5 + 1.4** | [S] |
| Gauge | 2.00 to 2.05 | [S] |
| Tyres | 14.00-20 [S]; **1.26** across, 0.37 wide, deep tractor tread | (g); picture 1.20 ± 0.06 [M] |
| Ground clearance | 0.40 | [S] |
| Cab roof | 2.68 | [S] |
| Tubes | **40, in 4 rows of 10**, each 3.0 long [S], bore 0.122; distance from middle to middle 0.15 [M, ±0.015] | |
| Pack, outside | 1.50 wide, 0.62 high, 3.0 long | [C] |
| Rocket | 2.87 long (g), 0.122 across | |
| Crew, weight | 3 [W] (US book: 5 [S]); 13.7 t (g) | |

| Axle | y | | Other lines | y |
|---|---|---|---|---|
| 1 | **-2.45** | | bumper, front | -3.62 |
| 2 | **1.05** | | cab, rear wall | -1.35 |
| 3 | **2.45** | | end of the frame | 3.73 |

Axles at z = 0.62. Single tyres all round, outer face at x = ±1.19.

## Shape in coordinates [M, ±0.10; camera from 20 points, scale by the wheelbase; heights may read 3 to 4 % low]

- **Bumper**: a plain channel, x ±1.05, z 1.00 to 1.20, black. Tow hooks below, a lattice step under it.
- **Grille**: upright, y = -3.42, x ±0.36, z 1.20 to 1.70: eight upright bars behind a rounded frame, hood 1.10 wide round it.
- **Bonnet**: from y = -3.45, z = 1.75 to the windscreen at y = -1.75, z = 2.05; 1.0 wide in front, 1.6 behind; rounded edges; pressed slots on its side.
- **Wings**: flat shelf at z = 1.60 with a lip 0.07 high, x 0.55 to 1.22, from y = -3.50 to -2.2, then falling behind the wheel to z = 0.75 at y = -1.35. The arch is cut with corners, not round. Lamp under it at x = ±0.85 to 0.95, 0.20 across, orange lamp beside it.
- **Cab**: windscreen in two panes, almost upright, lower edge y = -1.75, z = 2.08, x ±0.80; upper edge y = -1.81, z = 2.46, x ±0.72, rounded corner panes; roof crowned to 2.62; rear wall y = -1.35. Mushroom-shaped **air intake** on the vehicle's right beside the bonnet at x = -0.83, y = -2.1, up to z = 2.25. Round search lamp and mirror on the left door post.
- **Behind the cab**: box and tank between the axles, x 0.85 to 1.15, z 0.65 to 1.30, y = -1.3 to 0.4; spare wheel standing behind the cab (g); one flat mudguard over both rear wheels at z = 1.45 with turned-down ends.
- **Launcher**: turntable 1.0 across at y = 2.0, z = 1.45 (g); cradle of plates x ±0.73. In travel the tubes lie level, from y = -1.15 to 1.85, middle z = 2.78 (g), mouths right behind the cab roof. **In the picture** they are raised about 45°, mouths at y about 1.6, z = 3.9. Tubes held by two frames; each has a small spiral groove guide, seen as a rib (g). Plain open mouths with a thicker ring at the end. Gunner's stand and sight on the left rear.

## What moves, and firing
- Elevation **0 to +55°**; traverse **102° left, 70° right** [S FAS]; others 120° and 60° [S]. It cannot fire flat over the cab: it turns aside first.
- **All forty in 20 s**, singly or in groups, from the cab or from a cable 64 m long [W]; the US book says 6 s [S]. Order: row by row; draw two a second. Flame short and orange, white smoke that runs along the ground behind, dust all round; the truck rocks on its springs at every shot, 2°, sideways when the tubes stand across.
- Reload by hand, **about 10 minutes** [S]: men push the rockets in from behind.
- Made ready in 3 minutes [W]. Speed 75 km/h (g).

## Wrecked
Cab burnt to bare sheet, glass and tyres gone, standing on the rims; tubes sagging and blackened, some burst open like petals; a ring of burnt earth (g).

# The older ones, for comparison

| | **BM-13-16** (1941-45) | **BM-14-16** (1952) |
|---|---|---|
| Truck | ZiS-6, then Studebaker US6; after 1945 ZiS-151 [W] | ZiS-151, later ZIL-157, ZIL-131 [W] |
| Launcher | **eight I-beam rails**, 16 rockets, one above and one below each; 5 m long (g) | 16 tubes, two rows of eight [W] |
| Rocket | 132 mm, 1.42 long, four fins (g) | 140 mm, 1.09 long (g) |
| Salvo | 7 to 10 s [W] | about 10 s (g) |
| Look | rails like a bed frame over the cab, steel flaps over the windscreen | short fat pack at the very back |

# Paint, markings, crew

- **M270**: as photographed: brown, dark green, **sand-coloured edges** and black in large curled patches (the US pattern before the three NATO colours). From about 1985 green, brown, black (values in Mechanized-Infantry.md). Gulf War: plain tan. Roofs bleach to grey.
- **BM-21**: one dull dark green all over; bumper, wheel centres and frame black or green; white number of three digits on the doors, white ring on bumper ends only for parades (g).
- Crew M270: at most the gunner's head and shoulders in the roof hatch (picture): fibre crewman's helmet, woodland suit. BM-21: driver and two men in khaki, steel helmet or cap with ear flaps; they fire from the cab or stand well aside with the cable.

Measured with `pictures.py measure`, linear RGB, median (90 %):

| What | Picture | Linear RGB |
|---|---|---|
| M270 brown, low sun | `MLRS_system` | 0.233 0.097 0.037 (0.270 0.134 0.062) |
| M270 dark green | `MLRS_system` | 0.019 0.031 0.016 |
| M270 sand edges | `MLRS_system` | 90 % value 0.717 0.529 0.367 |
| M270 roof against the sky | `MLRS_system` | 0.457 0.409 0.355 |
| Truck and pods, old plain green | `MLRS_system` | 0.046 0.055 0.040 |
| Ural door, overcast, snow about | `BM_21…` | 0.124 0.122 0.108 (0.168 0.172 0.156) |
| Ural bonnet, sky on it | `BM_21…` | 0.266 0.282 0.279 |
| Tubes, against the light | `BM_21…` | 0.012 0.011 0.008 |
| Tyre | `BM_21…` | 0.036 0.040 0.047 |

To use (albedo): M270 brown 0.13 0.07 0.04, green 0.045 0.06 0.035, sand 0.36 0.27 0.18, black 0.03 (hue from the picture, darkness from FS 595). Ural: 0.072 0.070 0.045: the photograph says nearly neutral grey-green with a warm tinge; RAL 6003, which model makers use as a stand-in, is given as #4C4623 and as #5C5E4C [S].

## Sources
[afvdatabase, MLRS](https://afvdatabase.com/usa/mlrs.html) · [weaponsystems.net, M270](https://weaponsystems.net/system/467-M270+MLRS) and [BM-21](https://weaponsystems.net/system/806-BM-21+Grad) · [globalsecurity, M26](https://www.globalsecurity.org/military/systems/munitions/m26.htm) · [designation-systems, MLRS](https://designation-systems.net/dusrm/app4/mlrs.html) · [British Army, GMLRS](https://www.army.mod.uk/learn-and-explore/equipment/artillery-and-air-defence/guided-multiple-launch-rocket-system-gmlrs) · [FAS, BM-21](https://man.fas.org/dod-101/sys/land/row/bm-21.htm) · [US Army history, BM-21](https://webdoc.sub.gwdg.de/ebook/p/2005/CMH_2/www.army.mil/cmh-pg/books/www/283b.htm) · [armyrecognition, BM-21](https://www.armyrecognition.com/military-products/army/artillery-vehicles-and-weapons/multiple-launch-rocket-systems/bm-21-grad-russia-uk) · [Ural-375D](https://koi.legion.wplus.net/guide/army/tr/ural375.shtml), all [S]. Wikipedia: M270 Multiple Launch Rocket System, BM-21 Grad, BM-14, Katyusha rocket launcher [W].

## Not found, and hosts wanted
- M270: axis of turning and hinge of the box, its inside, the rear. Wanted: `afvdatabase.com` (photographs all round), `globalsecurity.org` (FM 6-60, chapter 1: drawings of the launcher in every position).
- BM-21: height and place of the tubes in travel, turntable, rear view; the sources differ by 0.3 m in width and height. Wanted: `man.fas.org` (Worldwide Equipment Guide 2001, drawings in two views of every Soviet vehicle in these sheets).
