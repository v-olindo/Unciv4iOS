# Device pass 1: performance

The owner's first five minutes on an iPhone 16 Pro (turn 1 to 4, one city, one unit, 3D map, landscape): "FPS is pretty low, and honestly even bad at points."
Nothing here lowers quality, resolution, draw distance or what a quality setting contains.

**What is known and how.** There was no phone and no Mac for this. Counts (calls, passes, pixels, garbage) come from the desktop build at 2622 x 1206 and hold on any device.
How iOS and MetalANGLE behave was read from the libraries inside the app (`gdx-backend-robovm-metalangle-1.14.2.jar`, disassembled). Milliseconds are those of a desktop
processor and only say how much one version takes compared with the other. What a phone has said so far is in the next section.

## First figures from the phone

iPhone 16 Pro (`iPhone17,1`, A18 Pro, iOS 27.3), build 43dfc87d, Options > Display > "Run benchmark".

| | Economy | Balanced | Full |
|---|---|---|---|
| Close up | 13.4 / 16.5 ms | 19.5 / 24.9 | 19.4 / 24.6 |
| Default view | 14.8 / 16.9 | 20.1 / 26.8 | 21.1 / 27.5 |
| Zoomed out | 13.3 / 14.5 | 18.7 / 29.7 | 21.9 / 30.3 |
| Panning | 15.1 / 17.0 | 21.8 / 28.0 | 22.0 / 27.9 |
| Fight | 15.4 / 18.1 | 21.6 / 28.2 | 20.2 / 26.1 |
| Wonder close-up | 11.0 / 14.8 | 15.3 / 21.1 | 14.2 / 19.2 |
| 3D memory, about | 40 MB | 77 MB | 101 MB |

Idle: 805 frames in 10 seconds with waves and trees moving, 2 with them at rest.

**The milliseconds are not the time a frame takes in a game.** That build called `glFinish` before and after each frame. They are the processor's time plus the GPU's time plus the way there and back, one after the other. In a game both work side by side, and the slower one sets the pace. The 38 to 46 frames a second it showed for Balanced and Full are its own speed, held up like that and rounded up to whole pictures of the display.

**The idle figure is the only one that was drawn as in a game**, in Full, at the default view: 120 a second for 3.4 seconds and 60 for the rest make 805. So:

- iOS grants 120 Hz. Confirmed.
- Full held 120 frames a second at the default view for those seconds.
- **Not known:** the rate while panning, zoomed out, in fights, on large maps, and on a warm phone.

**Pixels, triangles or processor?** These figures do not say. Triangles matter little: 205,000 cost about as much as 518,000. But Economy has 56% of the pixels and still takes 14.8 of 20.1 ms. Even if all that differs were pixels, some 8 ms would be left that have nothing to do with the pixels of the 3D picture: processor, interface, waiting. The GPU may also clock itself down when it has to wait in every frame.

**Also confirmed by that installation** (launch log and a full run of the benchmark):

- `[GpuHints] discard true, vertex arrays true`: MetalANGLE has both extensions, and all three qualities were drawn with them without a crash. The screen without a depth buffer works, too.
- The shaders of all three qualities compile under MetalANGLE. No guard has switched anything off, as far as the results show.
- libGDX does not know this phone (`Machine ID: iPhone17,1 not found`) and guesses 492 pixels per inch instead of 460. Nothing of ours asks for the density (looked for `ppi`, `ppc` and `density` in all sources), so nothing has the wrong size.

The GPU's own clock (`Timer`) came later and works too, see the next figures.

### What the benchmark tells now

The same button, about three minutes. In "Copy results":

- **`as in a game`** for each view: frames a second, and separately what the processor did, what the GPU did, and how long it waited for the screen. The GPU's time comes from its own clock (`EXT_disjoint_timer_query`; the library in the app has it and takes it from Metal's command buffers).
- **`one after the other`**: the old figure, with the processor's share.
- **`What it costs`**, for Balanced and Full: the 3D picture drawn four times a frame, so that the GPU has no time to rest, with one thing left out at a time: the ground's textures and light, the smoothing, roads and borders, trees and buildings, units, three quarters of the pixels, the interface. The difference to "all of it", divided by four, is what that part costs. "All of it again" at the end shows whether the phone has slowed down meanwhile.

The recommended quality is now the best one that keeps 60 frames a second as in a game. The full benchmark has the same way of measuring as `pan-free` and `rest-free`, with `gpuP50`, and the frame meter has the GPU's time for every frame. All of it is only there while something is measured.

### After the merge with the tree cut-outs and the slim interface (fa271b64)

- **The benchmark was run from end to end in the sim**: 18 views, 20 stages, idling. Each switch leaves out what it should. `no trees and buildings` keeps the animals, and in Full the shadows of trees in the shadow map, which is only drawn when something has moved.
- **The new interface costs next to nothing per frame**: 3% to 4% of the processor's time of a frame in `early` (without the optimizing compiler, about 0.05 ms), most of it finding room for the names of cities (`placePlates`). In `What it costs`, leaving it out changed less than two runs of the same thing differ.
- **The animals' new bodies cost more than half of a frame**, as they were made anew for each picture. An animal stands still two thirds of the time: then body and legs are copied now, and only the head is made. The points of a circle are worked out once. The same picture: 115,000 copies compared with the original, bit by bit.

| Processor per frame, `early`, one after the other on the same machine | before the merge | after it | now |
|---|---|---|---|
| panning | 1.3 ms | 2.0 | 1.5 |
| at rest | 1.2 to 1.3 | 1.8 to 1.9 | 1.4 |

`late-middle` was as quick as before the merge (8.8 against 9.0 ms, on a busier machine).

## Second figures from the phone: 118 to 120 everywhere

The same iPhone 16 Pro, build fa271b64, the new "Run benchmark". Frames a second as in a game, then processor / GPU, middle values in milliseconds:

| | Economy | Balanced | Full |
|---|---|---|---|
| Close up | 118, 4.8 / 6.1 | 120, 3.4 / 6.3 | 120, 3.3 / 6.8 |
| Default view | 120, 5.4 / 6.1 | 120, 3.5 / 6.3 | 120, 3.7 / 6.4 |
| Zoomed out | 120, 4.0 / 6.2 | 118, 3.9 (slowest of 20: 10.6) / 5.3 | 120, 3.9 (10.6) / 5.4 |
| Panning | 120, 5.3 / 6.0 | 120, 3.6 / 6.4 | 120, 3.6 / 6.4 |
| Fight | 118, 5.3 / 6.1 | 120, 3.5 / 6.2 | 120, 3.9 / 7.2 |
| Wonder close-up | 120, 2.8 / 6.4 | 119, 4.3 / 6.3 | 119, 4.6 / 5.9 |

Slowest of 20 for the GPU: 7.0 to 7.7 ms everywhere. Idle: 779 frames in 10 seconds with waves and trees moving, 2 at rest. Recommended by the game: Full.

What it costs, everything drawn four times so that the GPU cannot rest (frames a second, GPU ms):

| | Balanced | Full |
|---|---|---|
| all of it, once | 120, 6.2 | 120, 6.3 |
| all of it, four times | 48, 36.7 | 37, 48.1 |
| **ground in one colour** | **120, 7.8** | **104, 12.3** |
| without smoothing | 39.2 | 47.5 |
| no roads and borders | 36.1 | 45.3 |
| no trees and buildings | 39.5 | 46.2 |
| no units | 39.0 | 46.3 |
| a quarter of the pixels | 104, 12.3 | 88, 16.6 |
| no interface | 42.8 | 50.7 |
| all of it again | 41, 42.5 | 36, 50.2 |

How to read that:

- **The display's 120 is reached in every view and quality.** The small world of this benchmark is not a late game: that is what the endurance run below is for.
- **The GPU's 6 ms in "as in a game" say little about how much room is left.** They are the same with Economy's plain shaders and 56% of the pixels as with Full. The likely explanation: the GPU lowers its clock until the work just fits between two pictures. Then a cheaper shader does not show as fewer milliseconds there, but as less power and heat. Not proven, as iOS does not tell the clock.
- **So the figures drawn four times are the ones to compare.** There the ground's fragment shader is nearly all of it: (36.7 - 7.8) / 4 = 7.2 ms for each picture in Balanced, (48.1 - 12.3) / 4 = 9.0 ms in Full. It goes with the pixels, not with triangles.
- Four times takes more than four times as long as once. "All of it again" is 4 to 16% slower than at the start, so the phone slows down under that load.
- **The rule for the rate is what ran:** 120 for 3 seconds after the last movement and 60 for the other 7 make 780. Counted: 779. Then nothing at rest.

### What was done with them

**1. The ground's shader asks before it computes.** Most of its work was for things that are not there: snow, sand, bare rock, cliffs, a river's bank, land under deep water. Each is asked for first now, and left out where it would come to exactly nothing. No texture is read less, so the picture cannot change. Steps of arithmetic for each pixel, from a compiler for Apple's GPU (Mesa's, for the M1; the A18's will differ a little):

| | Balanced before | now | Full before | now |
|---|---|---|---|---|
| level meadow | 534 | 294 | 600 | 359 |
| meadow beside hills | 720 | 294 | 789 | 359 |
| dry land at the shore | 777 | 294 | 845 | 359 |
| open water | 413 | 367 | 464 | 418 |

**The same picture:** in the game each view was drawn with the old shader and the new one in the same frame and compared bit by bit: 38 views of an early game, a late game and a map with every terrain beside every other in Balanced, 18 of these in Economy, and 31 in Full. The largest difference in any colour of any pixel is 1 of 255, on a handful of the 351,000 pixels. Economy has not a single one. (Two places have more, where labels or fog were fading in, and there the old shader differs from itself by as much.)

What it brings on the phone can only be seen there: in "all of it" of `What it costs`, and in the endurance run.

**2. Zoomed out, every fourth frame took much longer** (10.6 instead of 3.9 ms). There all people are small, and whoever stands about is posed again every 30 ms: all of them in the same frame. That dates from the days when such frames were rare. Now they take turns (`Rounds`): as often as before, a few in each frame. Processor, in the sim without drawing, zoomed out:

| | slowest of 20 | slowest of 100 | slowest of all |
|---|---|---|---|
| Balanced, before | 0.47 ms | 1.46 | 2.43 |
| Balanced, now | 0.58 | 0.63 | 0.84 |
| Full, before | 0.47 | 1.44 | 1.57 |
| Full, now | 0.57 | 0.61 | 0.69 |

The sim draws some 500 frames a second there, so only one in 15 or more was a slow one, and the usual frame has a little more to do now. At 120 it was every fourth.

**3. Full is where this phone starts.** iPhone 16 Pro, 16 Pro Max, 17 Pro and 17 Pro Max start with Full, once for each installation (`MapQualityByDevice`): only the first two are known to be fast enough by measuring, or by having the same chip, and the others have its successor. A chosen Economy stays, and whoever goes back to Balanced afterwards keeps that. All other devices keep Balanced: they were not measured, and Full takes some 24 MB more.

**4. A run that lasts:** see "What to run on the phone".

### How to read the next ones

| If in `as in a game` | then |
|---|---|
| about 120 everywhere | nothing to cut for speed, only for heat |
| the processor takes more than 8 ms | look there first; a cheaper shader would change nothing |
| the GPU takes more than 8 ms | cut what `What it costs` shows as largest |
| neither, but fewer than 120 | the wait for the screen, or iOS |

One proposal for the shaders is off the list: `mediump` instead of `highp`. The library's translator to Metal has no `half` type at all (looked for in its program text), so both would come out the same.

## What was wrong, most important first

### 1. The game asked for 30 frames a second, and for 10 while nobody touched it

- `IOSLauncher` set `preferredFramesPerSecond = 30`. On a 120 Hz display every picture was shown four times, however quick the phone. That alone is "low", on any map.
- Waves, trees and animals moved at 10 a second (`MAX_AMBIENT_FPS`). That is most of what moves on a map with one unit.
- `CADisableMinimumFrameDurationOnPhone` was missing in `Info.plist.xml`: without it iOS allows an iPhone app 60 at most.

**Now** the game asks for 120, the key is there, and what moves by itself moves at the rate of the display. It still stops 20 seconds after the last touch, under popups and in Low Power Mode, and goes to half the rate 3 seconds after it, see 10.
**Confirmed on the phone:** iOS grants 120, see above.

### 2. The display's clock was thrown away and made anew all the time

MetalANGLE's `MGLKViewController` has a `CADisplayLink`. With on-demand rendering, the first frame nobody asked for ends in `pause`, which removes and frees it; the next request ends in
`resume`, which makes a new one. Both also write to the system's log (`NSLog`). With ambient motion from a timer that was ten times a second. At 120 Hz it would have happened in the middle of gestures too, whenever a
frame came between two touches.

**Now** ambient frames follow each other, and `FramePacing` keeps frames coming while a finger is down and half a second after.

### 3. Building stopped the frame it happened in

At least 8 ms of each frame went to building chunks while the map moved: all of a frame at 120 Hz. When something in view was missing and the map rested, which includes a finger that holds still for a moment, it was
40 to 80 ms.

**Now** 2 ms while moving at 120 Hz (a quarter of the frame, the same share of the time as before at 30), and about two thirds of the time but no more than some 16 ms a frame for a gap in a resting view. Where drawing is slow, as in the sim, nothing changes.
**Not measured:** how long a gap stays on the phone.

### 4. Hitches when something was used for the first time

| What | Before | Now |
|---|---|---|
| Shaders compiled when first needed, such as the ground's on zooming in | on the render thread, in the middle of a gesture | all of them compiled, and drawn with once, behind the loading picture. Metal makes its pipeline at the first draw |
| Detailed model of a unit | unpacked on the render thread. Most garbage of one frame in `late-middle`: 5,484 KB | unpacked by another thread, 698 KB |
| Models of units that come into view | read when they were in view | read ahead by another thread, from 16 units of the world (about 10 tiles) beyond the edge |

Found on the way: two threads that read models at once shared a vector for unpacking directions, so directions of the light on units could come out wrong. Each has its own now.
**To be confirmed on the phone:** how much longer loading takes. The log says `All shaders made ready in ... ms`.

### 5. Garbage in every frame

RoboVM's collector stops the game to look through the whole heap whenever about a third of it has been handed out. At 120 frames a second garbage per frame counts four times as much as at 30.

| Balanced, middle value of a frame | before | now |
|---|---|---|
| `early`, panning | 25.2 KB | 9.2 KB |
| `early`, at rest | 24.0 KB | 8.1 KB |
| `late-middle` | 134.8 KB | 20.7 KB |
| `late-near` | 56.4 KB | 13.6 KB |
| `late-far` | 167.1 KB | 40.4 KB |

More than half of it in the early game was one function object for each label layer of each tile in view. Pauses of the collector on the phone: not measured, the frame meter marks them.

### 6. Pictures loaded and stored for nothing

The GPU of an iPhone works tile by tile in fast memory of its own. What is not cleared at the start of a pass is read from main memory first, what is not dropped at the end is written back.

| Each frame | before | now |
|---|---|---|
| Render passes | 3 | 2 |
| Screens full of pixels painted (`early`, with the interface) | 3.8 | 2.8 |
| Colour buffers loaded or stored for nothing, 12.6 MB each | 3 | 0 |
| Depth buffers loaded or stored for nothing, 6.3 MB each | 5 | 0 |

By arithmetic that is up to 69 MB a frame. MetalANGLE may have avoided some of it already.

- The backdrop of the interface was painted over the whole window, stored, and then covered by the map. It is left out when the map covers the window, and the window is cleared when the map is about to be shown.
- The map's buffer was only cleared in depth, so the old picture was loaded.
- The screen had a depth buffer nobody uses: 6.3 MB less.
- Depth of the map and of the shadow map is dropped with `EXT_discard_framebuffer`, through a binding of our own (`IOSGpuHints`).

### 7. Processor time and calls

| Balanced | before | now |
|---|---|---|
| Processor, `early`, panning (without the optimizing compiler, closer to RoboVM) | 2.1 ms | 1.1 ms |
| Processor, `late-middle`, the same | 5.2 ms | 3.5 ms |
| Processor with it: `early` / `late-middle` / `late-near` / `late-far` | 1.4 / 3.1 / 2.1 / 2.3 ms | 0.9 / 2.4 / 1.2 / 2.0 ms |
| Calls to OpenGL, `early`, usual zoom | 2,342 | 1,038, since the second round 891 |
| Calls, `late-middle`, the four places | 3,167 to 3,380 | 1,441 to 1,844 |

- 70% of all calls told OpenGL again how the vertices of a mesh are laid out. Meshes that stay use vertex arrays now (`MapMesh`, `OES_vertex_array_object`). Since the second round those that are filled again, too: outlines, signs, units' shadows, small life. Their buffers keep their names, so the arrays stay good.
- Animals are made anew each frame, a third of the processor time of an early game. Now only those in view, with the height of the ground remembered while they graze.
- Name plates, highlights and marks looked at every tile of the world in each frame, now mostly at what is in view.

### 8. A tap that selects something

Every tap on a unit, city or tile asked for a full update of the world screen: each tile of the map, all city names made anew, roads, fog, minimap.

| Processor in that frame, Balanced, without the optimizing compiler, middle value (longest of 200) | before | now |
|---|---|---|
| Tap that selects, `early` | 9.4 ms (51) | 3.9 ms (34) |
| Tap that selects, `late-middle` | 52.0 ms (69) | 7.2 ms (21) |
| Garbage of such a tap, `late-middle` | 10,605 KB | 412 KB |
| Full update, as after a move, `early` | 9.4 ms | 6.2 ms |
| Full update, `late-middle` | 52.0 ms | 24.8 ms |
| Garbage of a full update, `late-middle` | 10,605 KB | 3,903 KB |

The 34 ms in `early` are the first tap of all, on code that desktop Java has yet to compile. The phone's is compiled ahead.

- **`WorldScreen.selectionChanged()`** is for whoever has changed nothing but what is selected or marked. It renews the marks, the reach, the flags of the units concerned and the panels, and leaves the rest. Whoever sets `shouldUpdate`, as before, still gets everything, and gets it when both are asked for. The 2D map, a selected spy and the yields lens always do it in full.
  Checked with 160 taps each in an early and a late game, on units, cities and tiles at random: after each one every mark, colour, crosshair, outline, icon and flag was compared with what a full update makes of it. All the same. Nine plates of cities stood in their short form in one and in full in the other, which is decided anew in each frame.
- **`panelsChanged()`**, the same, when a notification folds itself up some seconds into a turn, or the lenses or the top bar are opened. That was a full update in the middle of whatever the player was doing, and the 74 ms frame of `late-far` that this document used to blame on building.
- In full updates: a view of each tile is no longer made anew each time (`GameView`), a city's button only if something on it has changed (`CityButton.read`: **whatever is added to the button has to be added there**), `Tile.isExplored` remembers its last answer, and the nearest city of a lone road is looked for among cities and not among all tiles.
- The selection card does nothing per frame. Per tap it reads its unit and is only rebuilt if that differs: 0.2 ms.

### 9. Long steps while far land is built

What is built is cut into steps, and no frame can be shorter than its longest step. While `late-far` opens and pans:

| | before | now |
|---|---|---|
| Steps over 8 ms | 129 | 3 |
| Longest | 63.9 ms | 11.3 ms |
| All steps over 2 ms together | 2,972 ms | 876 ms |
| Longest frame of the pan (200) | 74 ms | 4.0 ms |

- **Trodden tracks** (`Tracks`): up to 42 searches for a tile, each measuring the same places of the land again. They are measured once now, and each neighbour is searched in a step of its own.
- **Stations** (`Ways.station`): to find out whether a road gets there without a sharp turn, all of it was laid over the land, for each possible place. The direction is enough. What was found is remembered.

The same tracks, roads and stations come out: the pictures below.

### 10. Heat and battery: a choice of rate

What an ambient frame costs does not depend on the rate, so power goes with the number of frames. On the desktop `early` takes 1.1 ms of processor and 2.8 screens of pixels for each. After one touch:

| After the last touch | Frames | |
|---|---|---|
| 10 a second for 20 s (before) | 200 | waves and trees visibly jerk beside a map that glides |
| 120 for 20 s | 2,400 | as smooth as it gets |
| **120 for 3 s, then 60** | **1,380** | 42% less than at 120, and waves and leaves are slow |
| 120 for 3 s, then 30 | 870 | cooler, but beside a map that glides at 120 a step at 30 is easier to see. Not looked at on a phone |

**60 it is** (`FramePacing.rate`). It only applies when nothing but scenery moves: a finger, a moving map, a unit on its way, a fight or land that is being built bring back 120 with the next frame. There is no jerk at the change, as 60 is exactly every second picture of 120, and all motion goes by the clock. The 3 seconds are there so that it does not change between two taps: each change makes MetalANGLE replace the display's clock once.
In the frame meter these frames are counted apart, or half of all would look like missed ones. The benchmark always runs at the full rate.
**To be confirmed on the phone:** the temperature after 15 minutes. If it is too warm, `RESTING` = 30 is the first thing to turn.

## If something new ends the game

Some things here only exist on iOS: the screen without a depth buffer, 120 frames a second, the two GL extensions behind `IOSGpuHints`, and since the benchmark asks the GPU for its time (`Timer`), a third one. A crash in a driver cannot be caught, so `NoveltyGuard` writes a note before each is tried (`Library/Novelties.txt`) and takes it back after four frames.
If the note is still there at the next start, that one stays off for good: `GpuHints` (the extensions) or `Screen` (depth buffer and 120 a second). One does not take the other with it, and the 3D map is not blamed (`StartGuard`).

- The game says so under Options > Display, with a button "Try faster drawing again". It works from the next start on.
- The frame meter's file and the benchmark have it as `offSinceCrash`; `nothing` is what it should say.
- Leaving the game during a try does not count. Stopping it from Xcode in the first seconds does.

**It cannot notice** a wrong picture: if the game runs but shows garbage or black, say so.

## Looked into, and not the problem

- **Overdraw and leaves.** The whole 3D scene paints 1.2 screens of pixels in `early`, 1.5 in `late-middle`. Shaders that leave out pixels (`discard`: trees, houses) paint 0.1 and 0.3. The ground is one screen and most of the cost.
- **The ground's shader** reads 8 to 14 textures a pixel, all in `highp`. The phone has shown that it is nearly all the GPU does. What it computes has been cut since, see above; what it reads has not.
- **The smoothing pass** reads 9 times a pixel; now 5 where there is no edge, with the same result.
- **The shadow map** is only drawn in Full, and only when something moved.
- **Textures** have mipmaps. Compressed formats were not tried: less memory, not a likely cause here.

## The same picture

![Before on the left, after on the right](screenshots/performance/before-after.jpg)

This is from the first round (1 to 7). Compared pixel by pixel, 12 views of an early and a late game. What differs: messages caught at another moment, animals in mid-step, signs that an open message had hidden. The late game in Full also has edges of shadows shifted by a fraction of a pixel (12,079 of 351,000 pixels): the shadow map keeps the framing of the view before. Two runs of the new build that came there from other views differ by more, 43,450.

The same 12 views before and after the second round (8 to 10): 77 to 20,454 of 351,000 pixels differ, all of it waves, trees, smoke, a shower of rain and blinking marks at another moment. Two runs of the version before differ from each other by as much (9,027 to 15,757).

## What to run on the phone

Unplugged, cool, not in Low Power Mode, and not started from Xcode.

0. **Options > Display > "Run benchmark"**, then "Copy results" and paste them into a message. This is the most important one now: it says where the time goes.
1. **Options > Display > "Show frame rate"** (under Performance). Then play for five minutes as on the first day: pan, pinch, select the unit and the city, end some turns. Then a large late game for two minutes. ![](screenshots/performance/frame-rate.jpg)
   Fps, slowest hundredth, worst frame of the last 240 frames, processor time, the GPU's time by its own clock (`GPU`; with a `+` it is how long it went on after the processor, where it has no clock), draw calls and triangles.
2. **Go to the home screen once.** That writes `frames-<date>.txt`, with every frame over 34 ms, whether garbage was collected in it, and what it was doing.
3. **Options > Advanced > "Full benchmark"**, once, and leave the phone lying there.
4. **Send back** both files from the Files app: On My iPhone > Unciv4iOS > Benchmarks: the newest `frames-....txt` and `benchmark-....json`. In a second run try Full.

5. **How it goes when it lasts:** Options > Advanced > "Full benchmark" > **"Endurance: 10 minutes of a late game"**. Unplugged, and leave it lying there: the screen stays on by itself. It plays turn 281 of a huge map with 48 civilizations and 739 units in the chosen quality: goes over the map, out and in, selects units, rests, ends turns. Your own game is saved first; afterwards you are in the main menu, where "Resume" brings it back. Offers and messages of other civilizations are turned down by themselves. Then send the newest `benchmark-....json` from the same folder. For each minute it has frames a second, the time from frame to frame, processor, GPU, how warm iOS says the phone is (nominal, fair, serious, critical), battery and memory. If the last minutes are like the first and it stays at nominal or fair, there is nothing left to do. The frames a second are fewer than 120 there on purpose: in the pauses it goes to 60.

How to read it:

| In the file | Means |
|---|---|
| `from frame to frame` p50 of 8.5 | 120 a second, as wanted |
| p50 of 17 with little `processor` | iOS does not grant 120: look at the key in `Info.plist` |
| high `processor` | our code or MetalANGLE; `processorP50` and `garbageKB` in the benchmark tell where |
| high `GPU, by its own clock` | the shaders: `What it costs` in the benchmark says which |
| `collected garbage` beside long frames | the collector |
| `selection updated` / `world screen updated` beside long frames | a tap / a move or a new turn, see 8 |
| `offSinceCrash` other than `nothing` | the game has once ended with something new, see above |

## What remains

- **Living portraits** still come from a timer, 15 to 30 a second.
- **A full update of the world screen** still comes after each move, attack and turn: 25 ms in `late-middle` where a tap now takes 7, once each time. Next in line would be the land and fog of the 3D map (`Map3DScene.update`) for the tiles that have changed only.
- OpenGL ES 3 instead of 2 was not tried, as nobody could have looked at the result.

## Never run on a phone or simulator

The endurance run on iOS, the shorter ground shader, the turns of small figures and Full as the start. In the sim all four have run.

## Checks

`scripts/preflight.sh`, all of it, on the code after the phone's second figures (abcfe50):

- Unit tests: 1,815, of which 24 skipped and one failed, `LocalModTransferServerTest`: it needs a Wi-Fi interface, and fails on the commit before this work, too.
- `:ios:verifyRoboVmApiCompatibility` passes.
- Benchmark in both orientations and all three qualities: all scenes within their budgets, no warnings. Memory: nothing grows with every round.
- Shaders: 67 of 67 programs compile and link as GLSL ES 1.00, with glslang and with ANGLE.
