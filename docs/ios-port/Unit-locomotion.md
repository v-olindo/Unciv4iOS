# How units move

Units used to slide over the land at a constant speed while a clip of five key poses ran beside it by the clock. Feet skated, men went sideways in the angles they stand in, carts lay level on slopes.
Now the way comes first: feet, wheels, tracks, oars and hulls follow from the distance covered and the land under them. [Before](screenshots/movement/before-hover-warriors.gif), [now](screenshots/movement/warriors.gif).

## Parts

| File (in `map3d/`) | Job |
|---|---|
| `Route` | The way through all tiles with rounded corners, and a table of when a unit is where: gentle start and halt, slower uphill, in rough country and through rivers, faster on roads. Pure, made once per move, unit tested |
| `Movements` | Makes routes, fits figures to the ground (height, slope ahead, tilt), keeps the `Motion` of those who move, prints and ruts, `Wash` behind ships |
| `Motion` | What each of a group remembers between frames: place, speed, next foot, how weary. Looks only at how a figure changes its place, so marches, charges, garrisons that run out and units that fall back all get their gait from it |
| `models/Gaits` | One gait per kind of skeleton. Works out all bones for a moment (`Step`) |
| `models/GaitSkeleton` | Bones as arrays of numbers. Starts from how the arms hold things in the model's own clip, then turns bones on top of that. Allocates nothing |
| `models/GunStores` | Shells, heaps of shot and sandbags belong to the gun in the models. When a model is read they go to an axle bone that nothing uses, so they can be put away on the way. No model file is changed |
| `Bearings` | Which unit moves in which way; how hard slopes are for it |

`Map3DView` calls these in `advanceMarches`, `placeFigure`, `moveFigures` and `poseOne`.

**Feet.** For each foot there is a place on the ground. While it is down it goes back exactly as fast as the body goes forward; the leg reaches for it with two joints, heel first and off the toe. Hips are as high as the legs allow.
Strides get longer with speed and shorter uphill, and the beat of the legs is speed divided by stride. Measured (`GaitsTest`, 15 models or speeds, level and slopes of 35%): a foot that is down drifts by at most 0.03 lengths of the leg, and is at most 0.05 off the ground.

**Ground.** People take the height under each of them and stay upright, with each foot on the slope. What is long (horses, chariots, engines, tanks) takes the heights under both ends and both sides and lies along the slope, at rest too. Contact shadows are tilted the same way.

**Blending.** Gait and clip are mixed within 0.14 s at the start and 0.3 s after the halt (0.12 s into a blow), so there is no pop from or to standing and fighting.

## Which model moves how

All 730 models, by skeleton; `GaitsTest.everyModelKnowsHowToMove` fails if one has none. People on foot are told apart by the unit's name (`Bearings`); units of mods by whether they are civilians, shoot or have a gun.

| Way | Units | What is seen |
|---|---|---|
| Warband | Warrior, Maori Warrior, Jaguar, Brute, Pictish Warrior, Marauder, Mohawk Warrior, Berserker | Loose run, each at their own step, one with the weapon over the shoulder, stragglers |
| Heavy | Spearman, Swordsman, Longswordsman, Samurai | Shorter strides, shield and weapon held steady, closer order |
| Drilled | Hoplite, Persian Immortal, Legion, Pikeman, Landsknecht, Tercio, Musketman, Musketeer, Janissary, Carolean, Rifleman, Mehal Sefari, Foreign Legion, Great War Infantry | In step, upright, no running; long guns on the shoulder |
| Skirmisher | Scout, Archer, Bowman, Slinger, Atlatlist, Skirmisher, Composite Bowman, Crossbowman, Chu-Ko-Nu, Longbowman, Minuteman | Bent low, light, widest spread |
| Modern | Infantry, Marine, Paratrooper | Low run, rifle across the chest |
| Skier | Norwegian Ski Infantry | Skis stay flat, one pushes and the other slides |
| Burdened | Settler, Worker (all eras) | Leaning under the load, arm swinging |
| Dignified | Great people, generals on foot, Missionary, Inquisitor | Long walking strides |
| Robot | Giant Death Robot | Slow, heavy walk |
| Rider | Horseman, Companion Cavalry, Horse Archer, Cataphract, Knight, Conquistador, Keshik, Mandekalu Cavalry, Lancer, Sipahi, Hakkapeliitta, Cavalry, Cossack, Hussar, Khan, mounted generals | Walk in four beats, trot in diagonal pairs with the rider rising, canter in three with the body rocking; neck, tail, a toss of the head at the halt |
| Camel | Camel Archer | Both legs of a side together, rolling |
| Elephant | War, African Forest and Naresuan's Elephant | Four-beat walk, swaying, trunk and ears |
| Chariot | War Chariot, Chariot Archer | Team as above, wheels by distance, the car rattles, not the horses |
| Crew | Catapult, Ballista, Trebuchet, Hwach'a, Battering Ram, Cannon, Gatling Gun, Artillery, Anti-Tank Gun, Anti-Aircraft Gun, Machine Gun | See below |
| Tracked | Landship, Tank, Panzer, Modern Armor, Mechanized Infantry, Mobile SAM, Rocket Artillery, spaceship parts on their transporter | Tracks and wheels by distance, hull sits back at the start and dips at the halt, turret kept steady, exhaust, more of it uphill |
| Ship | All ships, Great Admiral, Work Boats, everybody embarked | Swell, bow up under way, heels in turns, oars stroke by distance, helm, sail; wash stays on the water |
| Aircraft | Fighters, bombers, helicopter, missiles | Curved way out of one circle and into the next, banking by the rate of turn, propellers and rotors |

**Crews** push from behind with their hands on the gun wherever their shoulders go. Uphill they get their hips and feet far back, lower their heads, take short steps and move the gun from heave to heave; downhill they hang back on stretched arms. The machine gun has no wheels and is carried.
[Cannon](screenshots/movement/cannon-up-and-down.gif), [catapult](screenshots/movement/catapult-up-and-down.gif).

**Small things.** Those at the back set off last and arrive last; the order loosens on the way. After a climb people catch their breath and one wipes his brow. Every foot or hoof raises dust, snow, or a splash in a river; prints and ruts stay in snow, sand, tundra and marsh until the next turn.

## How long it takes

Seconds at the usual zoom on easy ground, before -> now. Marches of others all run at the same time at the start of the turn.

| Tiles | On foot | Riders | Engines and guns | Tanks | Before (all) |
|---|---|---|---|---|---|
| 1 | 0.9 to 1.05 | 0.70 | 1.38 | 0.86 | 0.5 |
| 2 | 1.4 to 1.6 | 1.08 | 2.1 | 1.32 | 1.0 |
| 4 | 2.1 to 2.5 | 1.65 | 2.6 | 2.0 | 1.6 |

Never more than 2.6, times 1.35 at most on hard ground. Close up people are drawn smaller against the land and get up to 1.5 times as long, or their legs would whirl. Turning round first adds up to 0.35, stragglers up to 0.22. The map goes to the next unit when the march is over, as before.
Catching their breath does not hold anything up. The game has no setting for the speed of units on the 3D map; to change it, change `Bearing.secondsPerTile` and `Route.LONGEST`.

## What it costs

36 units of 12 kinds on the march at once, Balanced, 1748 x 804, software renderer, the same save with the old and the new code:

| | Draw calls | Triangles | Allocated per frame | Frame (processor draws, varies by some 10%) |
|---|---|---|---|---|
| Zoom 1, before | 53 | 359,000 | 30 KB | 109 ms |
| Zoom 1, now | 55 | 379,000 | 29 KB | 120 ms |
| Zoom 0.8, before | 46 | 305,000 | 29 KB | 113 ms |
| Zoom 0.8, now | 46 | 305,000 | 29 KB | 107 ms |

At zoom 1 the difference is one unit more or less in full detail at that moment. At rest the same scene allocates 26 to 28 KB a frame, so what is left does not come from moving. What moving itself allocates is one object per puff, print or piece of wash, each capped (90, 220).

Posing one figure, on this machine, none of it allocates (`GaitsTest.posingMakesNoObjects`):

| | Reading the clip, before | Gait, now |
|---|---|---|
| Warrior | 1.4 µs | 0.8 µs |
| Horseman | 1.9 µs | 1.3 µs |
| Cannon with crew | 2.5 µs | 1.5 µs |
| Tank | 1.9 µs | 0.4 µs |
| Trireme | 1.3 µs | 0.4 µs |

During the 0.14 and 0.3 s of blending both are worked out. Nothing is drawn for this once everybody stands: about 0.65 s after most marches, 1.3 s for riders, 1.8 s after a climb.

## Looking at it

- `scripts/map3d-camera.sh stage.txt orders.txt` with `march out.gif ...` films any unit along any path, `0,1!1,1` an order or attack, `marching ...` prints what it costs (`MapCamera.kt`).
- `GaitSheetMaker` draws a cycle of any model from the side in seconds, without the game.


## Films

[Warriors before](screenshots/movement/before-hover-warriors.gif) and [now](screenshots/movement/warriors.gif), [catapult before](screenshots/movement/before-hover-catapult.gif) and [now](screenshots/movement/catapult-up-and-down.gif),
[cannon](screenshots/movement/cannon-up-and-down.gif), [musketmen over two hills](screenshots/movement/musketmen-over-hills.gif), [horsemen](screenshots/movement/horsemen.gif), [elephant](screenshots/movement/elephant.gif),
[settler](screenshots/movement/settler.gif), [archers in snow](screenshots/movement/archers-in-snow.gif), [through a river](screenshots/movement/ford.gif), [tank](screenshots/movement/tank.gif),
[trireme](screenshots/movement/trireme.gif), [destroyer](screenshots/movement/destroyer.gif), [into a boat](screenshots/movement/embark.gif), [fighter to another base](screenshots/movement/fighter.gif), [into a fight and back](screenshots/movement/into-a-fight.gif).

## Known gaps

- Nothing of this has run on an iPhone. Frame times above are those of a software renderer; only draw calls, triangles and allocations carry over.
- Seen in films of the game: the units listed there. Drawn from the side with `GaitSheetMaker`: Warrior, Musketman, Infantry, Horseman, Camel Archer, War Elephant, War Chariot, Cannon, Catapult, Artillery, Machine Gun, Anti-Aircraft Gun, Trebuchet, Battering Ram, Legion, Archer, Norwegian Ski Infantry, Great Scientist, Giant Death Robot, Helicopter Gunship. All others use one of these ways and were only checked by the tests, not looked at one by one.
- The crews of catapult, ballista, trebuchet, battering ram and hwach'a have arms that are one piece with the trunk. Downhill they cannot stretch them, so they hold back less than gun crews do.
- An anti-aircraft gun has neither wheels nor a trailer in its model. It is pushed just clear of the ground.
- Feet have no joint of their own, they tilt with the shin. Where the ground bends within one step (the foot of a cliff) a foot can be a little off it.
- On a bridge units use the height of the land, as before, not that of the bridge.
- On the way to an attack (`Fight3D`) the pace is as it was, 0.35 s a tile, straight from middle to middle. Legs fit it, but it is a sprint.
- In Economy there is no dust and there are no prints. Movement is the same.
- Models of mods with a skeleton of their own still play their walk clip by the clock.
