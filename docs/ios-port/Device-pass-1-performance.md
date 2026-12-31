# Device pass 1: performance

The owner's first five minutes on an iPhone 16 Pro (turn 1 to 4, one city, one unit, 3D map, landscape): "FPS is pretty low, and honestly even bad at points."
Nothing here lowers quality, resolution, draw distance or what a quality setting contains.

**What is known and how.** There was no phone and no Mac for this. Counts (calls, passes, pixels, garbage) come from the desktop build at 2622 x 1206 and hold on any device.
How iOS and MetalANGLE behave was read from the libraries inside the app (`gdx-backend-robovm-metalangle-1.14.2.jar`, disassembled). Milliseconds are those of a desktop
processor and only say how much one version takes compared with the other. **No frame rate on the phone has been measured yet**; "What to run on the phone" is how to get it.

## What was wrong, most important first

### 1. The game asked for 30 frames a second, and for 10 while nobody touched it

- `IOSLauncher` set `preferredFramesPerSecond = 30`. On a 120 Hz display every picture was shown four times, however quick the phone. That alone is "low", on any map.
- Waves, trees and animals moved at 10 a second (`MAX_AMBIENT_FPS`). That is most of what moves on a map with one unit.
- `CADisableMinimumFrameDurationOnPhone` was missing in `Info.plist.xml`: without it iOS allows an iPhone app 60 at most.

**Now** the game asks for 120, the key is there, and what moves by itself moves at the rate of the display. It still stops 20 seconds after the last touch, under popups and in Low Power Mode.
**To be confirmed on the phone:** that iOS grants 120. Apple calls the number a hint, and some developers report 60 or 90.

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
| Calls to OpenGL, `early`, usual zoom | 2,342 | 1,038 |
| Calls, `late-middle`, the four places | 3,167 to 3,380 | 1,441 to 1,844 |

- 70% of all calls told OpenGL again how the vertices of a mesh are laid out. Meshes that stay use vertex arrays now (`MapMesh`, `OES_vertex_array_object`).
- Animals are made anew each frame, a third of the processor time of an early game. Now only those in view, with the height of the ground remembered while they graze.
- Name plates, highlights and marks looked at every tile of the world in each frame, now mostly at what is in view.

## Looked into, and not the problem

- **Overdraw and leaves.** The whole 3D scene paints 1.2 screens of pixels in `early`, 1.5 in `late-middle`. Shaders that leave out pixels (`discard`: trees, houses) paint 0.1 and 0.3. The ground is one screen and most of the cost.
- **The ground's shader** reads 8 to 14 textures a pixel, all in `highp`. By arithmetic an A18 Pro has room for it, so it was left to the session that works on it. If the phone shows a high GPU time, this is the place.
- **The smoothing pass** reads 9 times a pixel; now 5 where there is no edge, with the same result.
- **The shadow map** is only drawn in Full, and only when something moved.
- **Textures** have mipmaps. Compressed formats were not tried: less memory, not a likely cause here.

## The same picture

![Before on the left, after on the right](screenshots/performance/before-after.jpg)

Compared pixel by pixel, 12 views of an early and a late game. What differs: messages caught at another moment, animals in mid-step, signs that an open message had hidden. The late game in Full also has edges of shadows shifted by a fraction of a pixel (12,079 of 351,000 pixels): the shadow map keeps the framing of the view before. Two runs of the new build that came there from other views differ by more, 43,450.

## What to run on the phone

Unplugged, cool, not in Low Power Mode, and not started from Xcode.

1. **Options > Display > "Show frame rate"** (under Performance). Then play for five minutes as on the first day: pan, pinch, select the unit and the city, end some turns. Then a large late game for two minutes. ![](screenshots/performance/frame-rate.jpg)
   Fps, slowest hundredth, worst frame of the last 240 frames, processor time, how long the GPU went on after it (`GPU +`, asked every 240 frames), draw calls and triangles.
2. **Go to the home screen once.** That writes `frames-<date>.txt`, with every frame over 34 ms, whether garbage was collected in it, and what it was doing.
3. **Options > Advanced > "Full benchmark"**, once, and leave the phone lying there.
4. **Send back** both files from the Files app: On My iPhone > Unciv4iOS > Benchmarks: the newest `frames-....txt` and `benchmark-....json`. In a second run try Full.

How to read it:

| In the file | Means |
|---|---|
| `from frame to frame` p50 of 8.5 | 120 a second, as wanted |
| p50 of 17 with little `processor` | iOS does not grant 120: look at the key in `Info.plist` |
| high `processor` | our code or MetalANGLE; `processorP50` and `garbageKB` in the benchmark tell where |
| high `waiting for the GPU` | the shaders, first that of the ground |
| `collected garbage` beside long frames | the collector |

## What remains

- **Every tap that selects something updates the whole world screen** (`WorldScreen.update`, all tiles of the map): one frame of some 20 ms on desktop in `early`, longer on large maps. The meter calls it `world screen updated`. The largest hitch left that is known. It is upstream code that other sessions work on too.
- **Building far land in a late game** still has single long steps: the search for a road's way (`Tracks.Search`) and stations (`Ways.raise`). One frame of 74 ms in 600 in `late-far` (87 before).
- **Living portraits** still come from a timer, 15 to 30 a second.
- **Heat.** 120 frames a second cost more than 30. If the phone gets hot in 15 minutes, `Map3DView.isAmbientActive` is the place to let ambient motion rest sooner, or `IOSLauncher.FRAMES_PER_SECOND` for all.
- OpenGL ES 3 instead of 2 was not tried, as nobody could have looked at the result.

## Never run on a phone or simulator

`IOSGpuHints` (discard and vertex arrays) compiles and passes the static check. Each is tried at the start, and what does not work is left out; the log says `[GpuHints] discard true, vertex arrays true`. The same drawing path with vertex arrays runs in the sim.

## Checks

- Benchmark in both orientations and all three qualities: all scenes within their budgets, no warnings. Memory: nothing grows with every round.
- Shaders: 64 of 64 programs compile and link as GLSL ES 1.00, with glslang and with ANGLE.
- Unit tests: 1,774, of which 23 skipped and one failed, `LocalModTransferServerTest`: it needs a Wi-Fi interface, and fails on the commit before this work, too. `:ios:verifyRoboVmApiCompatibility` passes.
- After the benchmark's build came one small change (how `IOSGpuHints` is bound, when models read ahead are let go). For it the unit tests, the iOS check and the scenes `early` and `late-middle` were run again.
