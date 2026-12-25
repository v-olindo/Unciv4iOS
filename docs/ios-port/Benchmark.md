# Benchmark

Plays fixed scenes in the real game without anybody touching it and writes down what they cost. The same code runs in the desktop sim, in the iOS simulator and on a phone. It answers two questions:

- **Has a change made the game heavier?** Draw calls, triangles, shader switches and memory hardly depend on the device, so they are checked on Linux against budgets, with every merge.
- **How fast is it on an iPhone?** Only an iPhone can tell. Until one has, no time is judged anywhere: see "Budgets for time".

Not to be confused with Options > Display > "Run benchmark" ([3D-architecture.md](3D-architecture.md#benchmark)), which flies over a small made-up world for two minutes and recommends a quality.

## Running it

**In the game:** Options > Advanced > "Full benchmark". The current game is saved first, then come the scenes, the results and the main menu. "Cancel" is at the top all the time.

**Desktop sim, no screen needed:** `scripts/benchmark.sh [landscape|portrait] [options]`. Prints tables; exit code 1 if something is over budget. Result, log and a picture of the results screen are in `build/benchmark/<orientation>`. It keeps settings and saves of its own and works on a copy of the build, so other work can go on meanwhile.

**Any start of the game:** the argument `--benchmark` or `--benchmark=<options>`. Without arguments (iOS): a file `start.txt`, empty or with options, in the folder where the results are. It is deleted when read, so it starts one run.

Options, separated by commas:

| | |
|---|---|
| `economy`, `balanced`, `full`, `all` | qualities of the 3D map; default: the one that is set |
| `scenes=early+late-far` | only these; the names are in the table below |
| `portrait`, `landscape` | turns an iPhone first; no effect on desktop |
| `frames=150`, `step=33` | frames per camera path, and by how many ms the game's clock goes on with each. The path stays the same. `benchmark.sh` uses 30 and 50, as software rendering takes 0.1 to 0.3 s for a frame |
| `exit` | ends the game when done (not on iOS, where apps do not end themselves) |

### iOS simulator, on the Mac

**The simulator draws with the Mac's GPU. Its times say nothing about an iPhone.** They are good for comparing two builds on the same Mac, and a run finds crashes and shaders that MetalANGLE refuses.

```bash
scripts/ios-sim.sh --benchmark=all      # build, install, start. UNTESTED as a script
scripts/ios-sim.sh --results            # copy the results to build/benchmark/simulator. UNTESTED
```

By hand:

```bash
# CONFIRMED on a Mac on 24 December 2026 (iPhone 16 simulator, iOS 26.5, Xcode 27.2), without the benchmark.
# The path of the app is from ios-uitests/README.md
xcrun simctl install <UDID> ios/build/default/robovm.tmp/UncivIOSPOC.app
xcrun simctl launch --console-pty <UDID> com.vincentolindo.unciv4ios

# UNTESTED: the arguments. The log ends with "[Benchmark] finished: ..."
xcrun simctl launch --console-pty --terminate-running-process <UDID> com.vincentolindo.unciv4ios --benchmark=all

# UNTESTED. Where the results are
open "$(xcrun simctl get_app_container <UDID> com.vincentolindo.unciv4ios data)/Documents/Benchmarks"
```

The app is built by `:ios:launchIPhoneSimulator`. CONFIRMED: that task builds, but did not start anything there and still reported success, see [ios/README.md](../../ios/README.md#simulator).

### iPhone, connected to the Mac

**UNTESTED, all of it.** Needs Xcode 15 or later for `devicectl`, a development build and Developer Mode on the phone.

```bash
# UNTESTED. Build, sign, install and run. What it needs before: ios/README.md, "On the owner's iPhone"
./gradlew --no-configuration-cache -Probovm.arch=arm64 \
    :ios:launchIOSDevice -PiosSkipSigning=false -PteamID=<TEAM ID> --args="--benchmark=all"

# UNTESTED. The identifier of the phone
xcrun devicectl list devices

# UNTESTED. Start the installed app again. If devicectl takes --benchmark for an option of its own, write -- before it
xcrun devicectl device process launch --device <identifier> --terminate-existing com.vincentolindo.unciv4ios --benchmark=all

# UNTESTED. Fetch the results
xcrun devicectl device copy from --device <identifier> --domain-type appDataContainer \
    --domain-identifier com.vincentolindo.unciv4ios --source Documents/Benchmarks --destination benchmarks
```

For figures worth keeping: not from Xcode with the debugger attached, phone unplugged, cool, not in Low Power Mode, screen on, 2 runs. Leave it lying there; a run in the background or turned meanwhile says so in its results.

### Getting the file off a phone without a Mac

UNTESTED on a device.

- On the results screen: "Save file" opens the system's file chooser, "Copy" puts all of it on the clipboard.
- In the Files app: On My iPhone > Unciv4iOS > Benchmarks. For this `Info.plist.xml` now has `UIFileSharingEnabled` and `LSSupportsOpeningDocumentsInPlace`. They show the app's Documents folder, where only the benchmark writes; saves and settings are in Library and stay hidden.

The last 10 results are kept. The file is written anew before and after each scene. If the game is ended from outside, it has `"finished": false` and `"running"` names the scene it was in.

## Scenes

Each in every quality asked for. Two games come with the app (`android/assets/benchmark`, 489 KB together): turn 281 of a huge map (471 KB, 48 living civilizations) and turn 14 of a medium one (18 KB).

| Scene | What happens | What for |
|---|---|---|
| `shaders` | all shaders of the quality are compiled at once | one that a device refuses shows here, by its compiler's message |
| `early` | turn 14: three zooms, pan of 12 tiles | light baseline |
| `late-open` | the huge save is read and opened | loading time |
| `late-far` | zoom 0.25 and 0.5, pan of 40 tiles as far out as possible | most land in view |
| `late-middle` | usual zoom, pan of 24 tiles | how the game is mostly played; most triangles |
| `late-near` | the three largest cities at zoom 2 and 3.5, pan of 4 tiles | detailed buildings and units |
| `late-zoom` | from the farthest to the nearest and back | everything changes its level of detail |
| `screens` | city, overview, tech tree, diplomacy, a leader: each opened twice | how long a tap on a button takes |
| `turn-281` | the turn is ended; the others' fights are played back | computers' turn, replay |
| `turn-282` | the same, with a nuclear strike in the replay | |
| `stress` | a Huge map with all major nations and city-states a player can ask for is made and shown, all of it in sight | generation, and the most that can be asked of it at the start |

Where this differs from a plain "new game with a fixed seed": the seed only fixes the land. Upstream shuffles nations, starting places and resources without a seed in about 25 places, so new games differ from run to run. For the baseline a save is used instead; `stress` lives with it, see "Variation".

**Settings** are those of a new installation, whatever the player has set, except quality, size of the interface, fullscreen and font. Zooming out goes to 0.25 as with "Max zoom out" at its most; no tutorials, reward cards or sound. The player's settings come back afterwards and are never overwritten on disk, also if the run is killed.

## What is measured

**Counted**, with the camera standing still, everything in view built and loaded, and ambient motion off. The highest value of the scene's places counts:

- `drawCalls`, `shaderSwitches`, `textureBindings`, `triangles`: all of a frame, with user interface and shadow maps, by libGDX's `GLProfiler`
- `meshMB`: meshes of the 3D map on the GPU; libGDX keeps a copy of them in memory
- `textureMB`: textures of the 3D map, computed from their sizes. Without the buffer it draws into, which depends on the screen (8 bytes a pixel, 24 MB on an iPhone 16 Pro, `screenBufferMB` in the facts) and without the atlases of the user interface, see below
- `heapMB`: Java heap in use after two collections, at the end of the scene. More about memory: "Where the memory goes"
- `glErrors`: errors OpenGL reported

**Timed**, while the camera flies its path and nothing is counted (counting costs time):

- `mean`, `p50`, `p95`, `p99`, `max`, `over33`, `over50`: work per frame, from its start until `glFinish` returns, in ms. Processor and GPU cannot work side by side then, so a frame in the game is never slower than this.
- `interval...`: from frame to frame, as seen by the player. iOS shows at most 30 a second (`IOSLauncher`), so 33 ms is the best there can be and `intervalsOver50` counts frames that were dropped.
- `millis`: loading (`makeGame`: file read; `screenAfterTap`, `pictureAfterTap`, `completeAfterTap`: until the screen is there, the map can be seen, nothing grows any more), `computersTurn` (to the next frame), screens (building them and their first frame; `first` and `again`)

**On iOS also**, before and after each scene: thermal state and battery; once for each run: model, iOS version, memory of the device, screen. All of it with bindings that come with RoboVM. Each question is asked on its own, and whatever Java can catch only makes that figure missing. What cannot be caught is an error inside iOS itself; all calls used exist since iOS 11 or earlier, and the app needs iOS 15.

Missing on iOS: how much memory the system counts against the app, and how much is left. RoboVM has no binding for it. Our own is on the branch `claude/benchmark-ios-memory` until it has been tried on a simulator. Until then: Xcode's memory gauge.

A scene is **FAIL** if a value is over its limit, if something did not work or the 3D map gave up; **WARN** if a value is over the warning level, the phone was hot (Serious or Critical), the game was in the background or a wait took too long. Budgets are for phones; on an iPad, which shows more land, nothing is judged.

## Budgets that do not depend on the device: enforced now

Economy / Balanced / Full, the higher value of landscape and portrait, measured in the sim on 24 December 2026 in the window of an iPhone 16; that of an iPhone 16 Pro has the same proportions and stays within them. **They say what the game needs today, not what an iPhone can take.** Warning: 10% more (small counts: 2 more on top). Limit: 25% more (4 more on top), as in the table.

| Scene | Draw calls | limit | Triangles, thousands | limit | Shader switches | limit | Texture bindings | limit |
|---|---|---|---|---|---|---|---|---|
| `early` | 94 / 104 / 104 | 122 / 134 / 134 | 184 / 372 / 372 | 240 / 475 / 475 | 15 / 16 / 16 | 23 / 24 / 24 | 27 / 31 / 33 | 38 / 43 / 46 |
| `late-open` | 182 / 192 / 191 | 232 / 244 / 243 | 784 / 940 / 998 | 990 / 1,185 / 1,258 | 16 / 17 / 17 | 24 / 26 / 26 | 30 / 34 / 35 | 42 / 47 / 48 |
| `late-far` | 186 / 186 / 186 | 237 / 237 / 237 | 724 / 797 / 797 | 915 / 1,007 / 1,007 | 12 / 13 / 13 | 19 / 21 / 21 | 28 / 31 / 32 | 39 / 43 / 44 |
| `late-middle` | 187 / 194 / 193 | 238 / 247 / 246 | 930 / 1,183 / 1,181 | 1,173 / 1,489 / 1,487 | 16 / 17 / 17 | 24 / 26 / 26 | 31 / 34 / 35 | 43 / 47 / 48 |
| `late-near` | 133 / 131 / 131 | 171 / 168 / 168 | 726 / 847 / 945 | 918 / 1,069 / 1,192 | 15 / 16 / 16 | 23 / 24 / 24 | 28 / 31 / 32 | 39 / 43 / 44 |
| `late-zoom` | 183 / 182 / 182 | 233 / 232 / 232 | 794 / 937 / 997 | 1,003 / 1,182 / 1,257 | 16 / 17 / 17 | 24 / 26 / 26 | 31 / 35 / 36 | 43 / 48 / 49 |
| `screens` | 19 / 19 / 19 | 28 / 28 / 28 | 38 / 38 / 38 | 58 / 58 / 58 | 4 / 4 / 4 | 9 / 9 / 9 | 21 / 21 / 21 | 31 / 31 / 31 |
| `turn-281` | 196 / 205 / 205 | 249 / 261 / 261 | 775 / 959 / 1,381 | 979 / 1,209 / 1,737 | 16 / 17 / 21 | 24 / 26 / 31 | 31 / 34 / 37 | 43 / 47 / 51 |
| `turn-282` | 136 / 148 / 190 | 174 / 189 / 242 | 803 / 963 / 1,436 | 1,014 / 1,214 / 1,805 | 16 / 17 / 21 | 24 / 26 / 31 | 30 / 34 / 37 | 42 / 47 / 51 |
| `stress` | 106 / 120 / 119 | 137 / 154 / 153 | 405 / 759 / 838 | 517 / 959 / 1,058 | 15 / 16 / 16 | 23 / 24 / 24 | 22 / 27 / 27 | 32 / 38 / 38 |

For all scenes:

| | measured, at most | warning | limit |
|---|---|---|---|
| Meshes on the GPU, MB | 48.0 (the game's own limit, `MESH_BUDGET_BYTES`) | 48.5 | 53 |
| 3D textures, MB, Economy / Balanced / Full | 24 / 31 / 55 | 27 / 35 / 61 | 30 / 39 / 69 |
| Java heap, MB (desktop Java with 2 GB, judged on desktop only; finds leaks) | 170 | 188 | 213 |
| GL errors | 0 | | 0 |

### Textures of the user interface and the flat map: 119 MB, not budgeted

`interfaceTexturesMB`. More than twice what the 3D map needs. All are loaded at the start and stay, also with the 3D map on. Computed from width x height x 4 bytes, a third more where there are smaller copies (mipmaps).

| Atlas | Pixels | MB |
|---|---|---|
| `Tilesets` | 2048 x 2048 | 21.3 |
| `AbsoluteUnits` | 2048 x 2048 | 21.3 |
| `ConstructionIcons` | 2048 x 2048 | 21.3 |
| `Icons` | 2048 x 2048 | 21.3 |
| `Tech` | 2048 x 1024 | 10.7 |
| `Flags` | 1024 x 1024 | 5.3 |
| `MapMarkers` (ours) | 2048 x 512 | 5.3 |
| `NationIcons` | 2048 x 512 | 5.3 |
| `Skin` | 2048 x 256, no mipmaps | 2.0 |
| `EasterEggs`, `PolicyIcons`, `ReligionIcons`, `UnitPromotionIcons` | 2048 x 128 each | 1.3 each |
| Together | | 119.3 |

`Tilesets` and `AbsoluteUnits`, 43 MB, are pictures for the flat map. What else uses them while the 3D map is on was not looked into.

**The GL error at the start** (`glErrorsBefore`, not counted for any scene): `Tilesets`, `AbsoluteUnits`, `Tech`, `Flags` and `EasterEggs` ask for a mipmap filter for magnifying, which OpenGL does not have. It refuses with GL_INVALID_ENUM, and libGDX's `Nearest` from before stays, so these pictures get blocky when enlarged. That is upstream (the image packer, since 2021), with a comment there that `Linear` gave strange results, so it was left. `MapMarkers` had the same and is ours: now `Linear`.

The budgets are in `BenchmarkBudgets.kt`. After a change that is worth what it costs: run `scripts/benchmark.sh landscape all` and `portrait all`, let `scripts/benchmark-table.py --budgets <both results>` print the rows, put them there and update this table.

## Where the memory goes

First figures from a simulator (24 December 2026, iPhone 16, build 80a1579e, save T281cap): 566 MB in the main menu, 952 MB with the game loaded, 1.05 GB later. How they were read is not known here, and it matters: "real memory" counts the app's files in memory too, "footprint" does not.

What the game asks for, measured in the desktop sim at the resolution of an iPhone 16 (2556 x 1179), Balanced, `late-open`:

| MB | Menu | Loaded | How known |
|---|---|---|---|
| Textures on the GPU | 147 | 203 | counted as they are made (`gpuTexturesMB`). 119 are the atlases above, 28 more are fonts and menu pictures; with the game come the 3D map's own and its 11.5 MB picture buffer |
| Depth buffers of the 3D map | 0 | 6 | counted |
| Meshes on the GPU | 0 | 31, zoomed out 50 | counted |
| libGDX's copies of them | 0 | 43, zoomed out 56 | counted (`nativeBuffersMB`) |
| The screen itself | 40 | 40 | **assumed**: three pictures of 11.5 MB and a depth buffer |
| Java objects in use | 23 | 145, after a turn 192 | desktop Java with references of 8 bytes, as on an iPhone. RoboVM's objects have another layout |
| **Together** | **210** | **470 to 510** | |
| Java heap taken but not in use | 21 | 170, after a turn 240 | desktop Java. RoboVM's collector is another one and **not measured** |
| **With that** | **230** | **640 to 680** | |
| Simulator | 566 | 952 | |
| **Not explained** | **about 340** | **270 to 310** | |

- **Loading a game** added 386 MB in the simulator. The game's own requests are 260 MB of that, with unused heap 410 to 450. So the growth is about what is to be expected.
- **What is missing is there in the menu already**, some 340 MB before any game. Candidates, none measured: the program itself (everything is compiled ahead of time), RoboVM's tables, iOS's own frameworks, MetalANGLE and its possible second copies of textures, the simulator's Metal. A phone may differ in all of these.
- Sound is small: of effects only those played are kept, as raw samples; music is streamed.
- The largest things we could change are the 119 MB of atlases and the Java heap.

**The next run on a simulator answers more.** Started with `--benchmark` (not from Options, as counting has to begin with the first texture), the result has under `device` the figures of the menu, named `... at start`, and `executableMB`; under `facts` of each scene the same as in this table, with `heapTakenMB` for all Java has taken from the system. With the branch `claude/benchmark-ios-memory` also the footprint. And as a simulator's app is a process of the Mac, the Mac can take it apart (UNTESTED):

```bash
footprint UncivIOSPOC                   # by kind; this is what counts on a phone
vmmap --summary "$(pgrep -n UncivIOSPOC)"   # also what is only mapped from files
```

Once in the menu and once with the game loaded. In both, "MALLOC", "IOSurface", "IOAccelerator" and "__TEXT" are of interest: native memory and Java heap, screen, GPU, program.

## Budgets for time and memory: to be calibrated on the owner's iPhone 16 Pro

They will be for this model only, `iPhone17,1` in the results (`device.model`). An older phone is slower and has less memory.

| iPhone 16 Pro | |
|---|---|
| Screen | 402 x 874 points, 1206 x 2622 pixels, 3 pixels a point |
| Safe area, upright | 62 points at the top, 34 at the bottom. The iPhone 16 has 59 and 34 |
| Safe area, lying | 62 at both sides, 21 at the bottom. iOS 26 may add some at the top; `device.safeInsets` in the result tells |
| Refresh rate | up to 120 a second; the game asks for 30 (`IOSLauncher`) |
| Memory | 8 GB. How much of it iOS leaves to one app is not published and changes with its version |

Sizes and insets are from [Use Your Loaf](https://useyourloaf.com/blog/iphone-16-screen-sizes/), not from the phone. `scripts/benchmark.sh` uses them; `scripts/ui-sim.sh start pro` shows the game in them.

**No figure here has been measured on an iPhone, so none is given and nothing is judged.** At 30 frames a second a frame has 33.3 ms; that is arithmetic, not a measurement.

| What | Where in the result | Warning | Limit |
|---|---|---|---|
| Frame while moving the map, `late-middle` | `frames.pan.p95` | to be calibrated | to be calibrated |
| Same, as far out as possible, `late-far` | `frames.pan.p95` | to be calibrated | to be calibrated |
| Zooming, `late-zoom` | `frames.zoom.p95`, `max` | to be calibrated | to be calibrated |
| Replay with a nuclear strike, `turn-282` | `frames.replay.p95`, `max` | to be calibrated | to be calibrated |
| Opening the huge save, `late-open` | `millis.pictureAfterTap` | to be calibrated | to be calibrated |
| The computers' turn, `turn-281` | `millis.computersTurn` | to be calibrated | to be calibrated |
| Opening a screen, `screens` | `millis.city again` and the others | to be calibrated | to be calibrated |
| Making the largest game, `stress` | `millis.makeGame` | to be calibrated | to be calibrated |
| Memory the system counts, any scene | `facts.footprintMBEnd`, only with the branch `claude/benchmark-ios-memory`; else Xcode's gauge | to be calibrated | to be calibrated |
| Heat after the whole run | `facts.thermalEnd` of the last scene | Fair or worse: to be decided | Serious (a warning already) |

To calibrate: two runs with `--benchmark=all` on the phone, compared with each other for what is noise; then decide what is good enough to play, and add it to `BenchmarkBudgets.kt`, for that model of iPhone only.

## Variation from run to run

Measured in the sim, Balanced, landscape, all from the same state of the code: three runs of the map scenes and screens, three of the turns, two of `stress`, partly side by side with others:

| | Difference between runs |
|---|---|
| Shader switches, 3D textures, GL errors | none |
| Draw calls | none in the three runs of the map scenes; over all runs that day 1 of up to 194. Not traced |
| Triangles | up to 0.2% (`stress`: below): animals and vehicles stand still for the count, but where they happen to be |
| Texture bindings | up to 1 of 35. Not traced |
| Meshes | mostly none, up to 7 MB below the limit: which chunks out of view are still kept depends on when they were built |
| Java heap | up to 6%, after turns 12% |
| Fights and strikes shown | none: 2 in turn 281, 8 and one nuclear strike in turn 282. Not guaranteed, see [Performance.md](Performance.md#why-the-same-turn-does-not-always-come-out-the-same) |
| `stress` | 4% of the triangles, 3 of 120 draw calls: another game each time, see "Scenes" |

One and two pixels per point give the same counts, so a phone with three should not differ either; that is not checked. Running only some of the scenes gives the same as running all.

## Comparing two results

`scripts/benchmark-compare.py <before.json> <after.json>`: lists what changed by more than 5% (times: 20%), exit code 1 if something got worse. Times only count if both are from the same model and not from software rendering. It warns if the runs differ in orientation, size or options.

## Before a build is installed

`scripts/preflight.sh` runs what can be checked on Linux: the unit tests, `:ios:verifyRoboVmApiCompatibility`, the benchmark in both orientations and all qualities, and the shaders. Exit code 0 only if all passed. `--quick` runs Balanced only.

**Shaders.** `scripts/check-shaders.py` takes all sources the game handed to OpenGL during the benchmark, ours and libGDX's, and compiles and links them as GLSL ES 1.00, which is what the GLES 2 context of the iOS build accepts:

- with `glslangValidator`, the reference compiler of Khronos (`apt-get install glslang-tools`)
- with ANGLE inside the Chromium of Playwright, if it is there. MetalANGLE is a fork of ANGLE, so this is the same parser and linker in a newer version, in the stricter mode for WebGL.

`#ifdef GL_ES` is taken as on the phone in both. Shaders are only seen if they are compiled: the scene `shaders` compiles all of the 3D map, the living portraits and the veil of the flat map. Not covered: a mod's or a new part's shader which the benchmark never reaches, and the number of texture units, which libGDX writes into its own shader (32 in the sim).

**What it cannot tell:** whether the native build and signing work, what MetalANGLE makes of a valid shader when it turns it into Metal, speed, memory limits, heat, touch and sound. The iOS simulator covers the first two in part, only a phone the rest.

## Evidence

From the preflight of commit 722e79a, about 14 minutes on 4 cores, all passed: [all it printed](screenshots/benchmark/preflight.txt), [the landscape result](screenshots/benchmark/sample-result.json), the results screen in [landscape](screenshots/benchmark/results-landscape.jpg) and [portrait](screenshots/benchmark/results-portrait.jpg). [With a shader broken on purpose](screenshots/benchmark/results-broken-shader.jpg). [The nuclear strike of `turn-282`](screenshots/benchmark/turn-282-nuclear-strike.jpg) while it is played.
