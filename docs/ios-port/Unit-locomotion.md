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
| `models/Pace` | The state of one person between frames, moved on by the time that has passed and not by frames |
| `models/EngineParts` | What engines and guns lack for the way, added to the mesh when a model is read (also on the thread that reads ahead: it never changes once made). No model file is changed. See *Crews* |
| `Bearings` | Which unit moves in which way; how hard slopes are for it |

`Map3DView` calls these in `advanceMarches`, `placeFigure`, `moveFigures` and `poseOne`.

**Feet.** For each foot there is a place on the ground. While it is down it goes back exactly as fast as the body goes forward; the leg reaches for it with two joints, heel first and off the toe. Hips are as high as the legs allow.
Strides get longer with speed and shorter uphill, and the beat of the legs is speed divided by stride. Measured (`GaitsTest`, 15 models or speeds, level and slopes of 35%): a foot that is down drifts by at most 0.03 lengths of the leg, and is at most 0.05 off the ground.

**Ground.** People take the height under each of them and stay upright, with each foot on the slope. What is long (horses, chariots, engines, tanks) takes the heights under both ends and both sides and lies along the slope, at rest too. Contact shadows are tilted the same way.
On a bridge they take the height of its deck (`Map3DScene.bridgeAt`) and go in file; the order closes up on roads and opens again behind ([film](screenshots/movement/close/bridge.gif)).

**Frame rate.** Everything that eases does so by `1 - exp(-rate * seconds)`, and steps are counted by distance. The same march at 30, 60 and 120 frames a second takes the same number of steps and differs by at most 0.021 of a cycle (`GaitsTest.motionDoesNotDependOnTheFrameRate`).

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
| Crew | Ballista, Hwach'a, Battering Ram, Gatling Gun, Anti-Tank Gun, Anti-Aircraft Gun, Machine Gun | See below |
| Rehearsed (`GaitSkeleton.isRehearsed`) | Catapult, Trebuchet, Cannon, Artillery, Tank, Panzer from Blender | Machine and crew are animated together: `walk` is played at the pace at which its wheels roll, without sliding, `settle` once when it halts, `reload` after a shot, `rest` when they have waited long ([units/Machines.md](units/Machines.md)) |
| Tracked | Landship, Tank, Panzer, Modern Armor, Mechanized Infantry, Mobile SAM, Rocket Artillery, spaceship parts on their transporter | Tracks and wheels by distance, hull sits back at the start and dips at the halt, turret kept steady, exhaust, more of it uphill |
| Ship | All ships, Great Admiral, Work Boats, everybody embarked | Swell, bow up under way, heels in turns, oars stroke by distance, helm, sail; wash stays on the water |
| Aircraft | Fighters, bombers, helicopter, missiles | Curved way out of one circle and into the next, banking by the rate of turn, propellers and rotors |

**Crews** push from behind with their hands on the gun wherever their shoulders go. Uphill they get their hips and feet far back, lower their heads, take short steps and move the gun from heave to heave; downhill they hang back on stretched arms. The machine gun has no wheels and is carried.
[Cannon](screenshots/movement/close/cannon.gif) ([half speed](screenshots/movement/close/cannon-slow.gif)), [catapult](screenshots/movement/close/catapult.gif) ([half speed](screenshots/movement/close/catapult-slow.gif)).
What `EngineParts` adds for them:

- Shells, heaps of shot and sandbags belong to the gun in the models. They go to an axle bone that nothing uses and are put away on the way.
- Catapult, ballista, trebuchet, hwach'a and battering ram have crews whose arms are one piece with the trunk. The arms get a bone of their own, so they can brace.
- Those engines have nothing at the height of a hand to push, except the ram. They get two handles, left and right of the throwing arm. These are there at rest too.
- The anti-aircraft gun gets a two-wheeled carriage, which is under the ground while the gun stands.

**Into a fight.** The way to the place an attack starts from is a `Route` too, at 0.8 of the time of a march, and goes over into the charge without a halt. The charge itself takes 0.50 s on foot and 0.38 s mounted, the way back 0.60 s ([film](screenshots/movement/close/charge.gif)).

**Small things.** Those at the back set off last and arrive last; the order loosens on the way. After a climb people catch their breath and one wipes his brow. Every foot or hoof raises dust, snow, or a splash in a river; prints and ruts stay in snow, sand, tundra and marsh until the next turn.

## How long it takes

Seconds at the usual zoom on easy ground. Marches of others all run at the same time at the start of the turn.

| Tiles | On foot | Riders | Engines and guns | Tanks | Ships | Before (all) |
|---|---|---|---|---|---|---|
| 1 | 0.73 to 0.86 | 0.58 | 1.10 | 0.70 | 0.80 | 0.5 |
| 2 | 1.12 to 1.32 | 0.89 | 1.69 | 1.08 | 1.23 | 1.0 |
| 4 | 1.72 to 2.0 | 1.37 | 2.0 | 1.65 | 1.89 | 1.6 |

Never more than 2.0, hard ground included. Close up people are drawn smaller against the land and get up to 1.35 times as long, or their legs would whirl. Turning round first and stragglers add up to 0.35 and 0.22.

**The player does not wait for it.** Orders and taps work at once while a unit is under way. If it gets a new order it goes on from where it is, without a halt (filmed with an order 0.4 s after the first). The map goes to the next unit after `Route.watchedFor`: 0.5 s a tile, at most 1.6, which is what it was before; the march ends by itself behind that.
The game has no setting for the speed of units on the 3D map; to change it, change `Bearing.secondsPerTile` and `Route.LONGEST`.

## What it costs

36 units of 12 kinds on the march at once, Balanced, 1748 x 804, software renderer, the same save with the old and the new code:

| | Draw calls | Triangles | Allocated per frame | Frame (processor draws, varies by some 10%) |
|---|---|---|---|---|
| Zoom 1, before | 53 | 359,000 | 13 KB | 109 ms |
| Zoom 1, now | 55 | 379,000 | 12 KB | 118 ms |
| Zoom 0.8, before | 46 | 305,000 | 10 KB | 108 ms |
| Zoom 0.8, now | 46 | 305,000 | 10 KB | 100 ms |

"Before" is the integration branch at 08a5a5e. At zoom 1 the difference is one unit more or less in full detail at that moment. At rest the same scene allocates 8 KB a frame. What moving itself allocates is one object per puff, print or piece of wash, each capped (90, 220).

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
- `lens 3 0 -0.02` in the orders magnifies the middle of the picture (`DebugUtils.MAP_LENS`), so figures are large while the game still moves them as at the usual zoom. `JAVA_TOOL_OPTIONS=-Dunciv.recordStep=0.02` films 50 frames a second.
- `GaitSheetMaker` draws a cycle of any model from the side in seconds, without the game.


## Films

Close, through the lens, 25 frames a second, most also at half speed as `<name>-slow.gif` (not the anti-aircraft gun, the bridge and the knights): [warriors](screenshots/movement/close/warriors.gif), [musketmen over a hill](screenshots/movement/close/musketmen.gif), [horsemen](screenshots/movement/close/horsemen.gif), [cannon up, down and up](screenshots/movement/close/cannon.gif), [catapult](screenshots/movement/close/catapult.gif), [settler](screenshots/movement/close/settler.gif), [tank](screenshots/movement/close/tank.gif), [anti-aircraft gun](screenshots/movement/close/aagun.gif), [trireme](screenshots/movement/close/trireme.gif), [five units at once](screenshots/movement/close/formation.gif), [legion over a bridge](screenshots/movement/close/bridge.gif), [knights attack](screenshots/movement/close/charge.gif).

At the usual zoom: [warriors before](screenshots/movement/before-hover-warriors.gif) and [now](screenshots/movement/warriors.gif), [catapult before](screenshots/movement/before-hover-catapult.gif) and [now](screenshots/movement/catapult-up-and-down.gif),
[cannon](screenshots/movement/cannon-up-and-down.gif), [musketmen over two hills](screenshots/movement/musketmen-over-hills.gif), [horsemen](screenshots/movement/horsemen.gif), [elephant](screenshots/movement/elephant.gif),
[settler](screenshots/movement/settler.gif), [archers in snow](screenshots/movement/archers-in-snow.gif), [through a river](screenshots/movement/ford.gif), [tank](screenshots/movement/tank.gif),
[trireme](screenshots/movement/trireme.gif), [destroyer](screenshots/movement/destroyer.gif), [into a boat](screenshots/movement/embark.gif), [fighter to another base](screenshots/movement/fighter.gif), [into a fight and back](screenshots/movement/into-a-fight.gif).

## Known gaps

- Nothing of this has run on an iPhone. Frame times above are those of a software renderer; only draw calls, triangles and allocations carry over.
- Seen in films of the game: the units listed there. Drawn from the side with `GaitSheetMaker`: Warrior, Musketman, Infantry, Horseman, Camel Archer, War Elephant, War Chariot, Cannon, Catapult, Artillery, Machine Gun, Anti-Aircraft Gun, Trebuchet, Ballista, Battering Ram, Settler, Worker, Great Merchant, Legion, Archer, Norwegian Ski Infantry, Great Scientist, Giant Death Robot, Helicopter Gunship. All others use one of these ways and were only checked by the tests, not looked at one by one.
- Feet have no joint of their own, they tilt with the shin. Where the ground bends within one step (the foot of a cliff) a foot can be a little off it.
- In Economy there is no dust and there are no prints. Movement is the same.
- Models of mods with a skeleton of their own still play their walk clip by the clock.
