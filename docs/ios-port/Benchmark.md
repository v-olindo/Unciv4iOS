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
| `frames=150`, `step=33` | frames per camera path, and by how many ms the game's clock goes on with each. The path stays the same. `benchmark.sh` uses 10 and 50, as software rendering takes up to a second for a frame |
| `rounds=4` or `repeat=4` | everything so many times without restarting the game, then back to the main menu, to see what stays in memory, see "What is never freed"; later rounds have `"round"` in the result. Up to 30 |
| `scenes=leaks` | one thing at a time, many times over, to find where memory is lost. Not part of a normal run |
| `scenes=endurance` | plays a late game on a huge map in real time and at the pace of the game, 10 minutes long, and writes down for each minute how fast it was and how warm the phone. Not part of a normal run, no budget. Also a button of the "Full benchmark", see [Device-pass-1-performance.md](Device-pass-1-performance.md) |
| `minutes=5` | how long `endurance` takes |
| `replay=60` | skips the rest of a replay after so many frames |
| `exit` | ends the game when done (not on iOS, where apps do not end themselves) |

### iOS simulator, on the Mac

**Which simulator:** an iPhone 16 Pro, as the owner has one (402 x 874 points, 3 pixels a point). Xcode did not come with it on that Mac, so it has to be made once. **UNTESTED**: whether Xcode 27.2 has this device type, `xcrun simctl list devicetypes` tells.

```bash
scripts/ios-sim.sh --create     # does this:
xcrun simctl create "iPhone 16 Pro" com.apple.CoreSimulator.SimDeviceType.iPhone-16-Pro <runtime id from: xcrun simctl list runtimes>
```

If it does not, an iPhone 17 Pro has the same screen: `DEVICE="iPhone 17 Pro" scripts/ios-sim.sh`. Results say in `device.model` what it was.

**The simulator draws with the Mac's GPU. Its times say nothing about an iPhone.** They are good for comparing two builds on the same Mac, and a run finds crashes and shaders that MetalANGLE refuses.

```bash
scripts/ios-sim.sh --benchmark=all      # build, install, start
scripts/ios-sim.sh --results            # copy the results to build/benchmark/simulator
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

CONFIRMED on 25 December 2026 (iPhone 17 Pro simulator, iOS 26.5): `./gradlew --no-configuration-cache :ios:launchIPhoneSimulator -Probovm.arch=arm64 -Probovm.device.name="iPhone 17 Pro" -Probovm.sdk.version=26.5 -PiosSkipSigning=true`, with `-PiosUiTestBuild=true` for the UI tests. With the script, for an iPhone 16 Pro: `SDK=26.5 [UI_TEST=1] scripts/ios-sim.sh`. A memory warning: `idb simulate-memory-warning --udid <UDID>`; `idb ui tap` does not work there.

The app is built by `:ios:launchIPhoneSimulator`. CONFIRMED: that task builds, but did not start anything there and still reported success, see [ios/README.md](../../ios/README.md#simulator).

**The next pass on the Mac (5)**: does the collector still take more with every round now that dead games are let go? No Simulator.app is needed. Each run goes on by itself until the log says `[Benchmark] finished: ...`; then Ctrl-C and the next. Settings reach the collector through `SIMCTL_CHILD_` (CONFIRMED in pass 4).

```bash
scripts/ios-sim.sh --create              # once: a simulator of an iPhone 16 Pro, the owner's phone. UNTESTED, see below
export DEVICE="iPhone 16 Pro" SDK=26.5   # the first is what it takes anyway; the simulator is started by itself
R="--benchmark=balanced,rounds=6"

scripts/ios-sim.sh $R                                                    # 1. builds. As it will be
SKIP_BUILD=1 SIMCTL_CHILD_UNCIV_COLLECT=0 scripts/ios-sim.sh $R          # 2. without collecting at safe points
SKIP_BUILD=1 SIMCTL_CHILD_GC_FREE_SPACE_DIVISOR=8 scripts/ios-sim.sh $R  # 3. collecting more often: compare p95 of the frames, too
SKIP_BUILD=1 SIMCTL_CHILD_GC_PRINT_STATS=1 scripts/ios-sim.sh --benchmark=balanced,rounds=2 2>&1 | tee gc.log    # 4. what each collection found
SKIP_BUILD=1 scripts/ios-sim.sh --benchmark=all                          # 5. budgets, landscape
SKIP_BUILD=1 scripts/ios-sim.sh --benchmark=all,portrait                 # 6. and portrait
scripts/ios-sim.sh --results
for RESULT in build/benchmark/simulator/*.json; do python3 scripts/benchmark-table.py "$RESULT" --facts; done
```

Of interest: `at-rest` of each round (`games alive at once`, which is after one collection right away, and `games alive at rest`, 5 seconds later: should be none; `heapTakenMB`, `heapMB`, `outsideJavaMB`), `collectionsAskedFor`, `longestCollectionMillis`, `allocatedMB`, and in `turn-282` one strike seen and shown.

### iPhone, connected to the Mac

The phone unlocked, in Developer Mode, by cable or in the same network. **CONFIRMED on 25 December 2026** on the owner's Mac: building and signing for the owner's iPhone 16 Pro (`--ipa`, or `./gradlew :ios:createIPA -Probovm.arch=arm64 -Probovm.archs=arm64 -PiosSkipSigning=false -PteamID=<TEAM ID>`, 88 seconds, 130 MB, signature good). **UNTESTED: everything that touches the phone.** What it needs before: [ios/README.md](../../ios/README.md), "On the owner's iPhone".

```bash
export TEAM=<TEAM ID>                             # not if ~/.gradle/gradle.properties has it. Never into the repository
scripts/ios-device.sh --ipa                       # only build, sign and check
scripts/ios-device.sh --benchmark=all             # build, install, start with the benchmark
SKIP_BUILD=1 scripts/ios-device.sh --benchmark=all,portrait
scripts/ios-device.sh --results                   # copies them to build/benchmark/device
```

By hand, in the form RoboVM's own launcher uses (`DeviceCtl.java` in its source):

```bash
# builds, signs, installs and starts in one
./gradlew --no-configuration-cache :ios:launchIOSDevice -Probovm.arch=arm64 -Probovm.archs=arm64 \
    -PiosSkipSigning=false -PteamID=<TEAM ID> --args="--benchmark=all"

xcrun devicectl list devices                      # the identifier of the phone
# starts what is installed. Without the lone -- devicectl would take --benchmark for an option of its own
xcrun devicectl device process launch --device <identifier> --console --terminate-existing com.vincentolindo.unciv4ios -- --benchmark=all
xcrun devicectl device copy from --device <identifier> --domain-type appDataContainer \
    --domain-identifier com.vincentolindo.unciv4ios --source Documents/Benchmarks --destination benchmarks
```

`DEVICECTL_CHILD_` before a name gives the app a variable, as `SIMCTL_CHILD_` does in a simulator.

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
| `early` | turn 14: three zooms, pan of 12 tiles, a view at rest in which only waves, trees and animals move (`rest`), taps that select a unit (`select`), and updates as after a move (`change`) | light baseline |
| `late-open` | the huge save is read and opened | loading time |
| `late-far` | zoom 0.25 and 0.5, pan of 40 tiles as far out as possible | most land in view |
| `late-middle` | usual zoom, pan of 24 tiles, then `select` and `change` | how the game is mostly played; most triangles |
| `late-near` | the three largest cities at zoom 2, 2.3, 2.6 and 3.5, pan of 4 tiles | detailed buildings and units |
| `late-zoom` | from the farthest to the nearest and back | everything changes its level of detail |
| `screens` | city, overview, tech tree, diplomacy, a leader: each opened twice | how long a tap on a button takes |
| `turn-281` | the turn is ended; the others' fights are played back | computers' turn, replay |
| `turn-282` | the same, with one nuclear strike. The computer players have no such weapons in this turn, as what they do with them differs between platforms (on iOS they never used one, on desktop always); an enemy's missile on Boston is their last move | fails if there is not exactly one strike, or it is not played back |
| `strike` | a nuclear missile on Boston, put there for this and taken away again | the strike by itself. **Fails if it is not shown** |
| `stress` | a Huge map with all major nations and city-states a player can ask for is made and shown, all of it in sight | generation, and the most that can be asked of it at the start |

Where this differs from a plain "new game with a fixed seed": the seed only fixes the land. Upstream shuffles nations, starting places and resources without a seed in about 25 places, so new games differ from run to run. For the baseline a save is used instead; `stress` lives with it, see "Variation".

**Settings** are those of a new installation, whatever the player has set, except quality, size of the interface, fullscreen and font. Zooming out goes to 0.25 as with "Max zoom out" at its most; no tutorials, reward cards or sound. The player's settings come back afterwards and are never overwritten on disk, also if the run is killed.

## What is measured

**Counted**, with the camera standing still, everything in view built and loaded, and ambient motion off. The highest value of the scene's places counts:

- In `screens`, what a screen costs once it rests. The heaviest frame on the way there is in the facts: for the city it is the one that draws its 3D picture, some 800,000 triangles, once
- `drawCalls`, `shaderSwitches`, `textureBindings`, `triangles`: all of a frame, with user interface and shadow maps, by libGDX's `GLProfiler`
- `meshMB`: meshes of the 3D map on the GPU; libGDX keeps a copy of them in memory
- `textureMB`: textures of the 3D map, computed from their sizes. Without the buffer it draws into, which depends on the screen (8 bytes a pixel, 24 MB on an iPhone 16 Pro, `screenBufferMB` in the facts) and without the atlases of the user interface, see below
- `heapMB`: Java heap in use after two collections, at the end of the scene. More about memory: "Where the memory goes"
- `glErrors`: errors OpenGL reported

**Timed**, while the camera flies its path and nothing is counted (counting costs time):

- Paths that end in `-free` are drawn as in a game, without `glFinish`: there `intervalP50` is how fast it is, `processorP50` what the processor does, `gpuP50` what the GPU says it does, and `p50` the same as `processorP50`
- `mean`, `p50`, `p95`, `p99`, `max`, `over33`, `over50`: work per frame, from its start until `glFinish` returns, in ms. Processor and GPU cannot work side by side then, so a frame in the game is never slower than this.
- `interval...`: from frame to frame, as seen by the player. An iPhone Pro shows at most 120 a second, others 60, so 8.3 or 16.7 ms is the best there can be; `intervalP50` well above that means that frames are missed.
- `processor...`: the part of the work until all was handed to the GPU. What is left of `mean` is the least the GPU needed longer.
- `garbageKB...`: Java objects made in each frame. RoboVM's collector stops the game to look at the whole heap, more often the more there is of it.
- `millis`: loading (`makeGame`: file read; `screenAfterTap`, `pictureAfterTap`, `completeAfterTap`: until the screen is there, the map can be seen, nothing grows any more), `computersTurn` (to the next frame), screens (building them and their first frame; `first` and `again`)

**On iOS also**, before and after each scene: thermal state, battery and `footprintMB`, what the system counts against the app; once for each run: model, iOS version, memory of the device, screen. The footprint is read by a binding of our own (`IOSMemory`), as RoboVM has none. On a simulator it was within some 5% of what the Mac's `footprint` said (106 / 453 / 670 / 768 / 725 MB against 106 / 469 / 702 / 789 / 732). `availableMB`, how much is left until the system ends the app, comes from the same place and is **only there on a phone, where it has never been tried**.

Each question is asked on its own, and whatever Java can catch only makes that figure missing. What cannot be caught is an error inside iOS itself.

A scene is **FAIL** if a value is over its limit, if something did not work or the 3D map gave up; **WARN** if a value is over the warning level, the phone was hot (Serious or Critical), the game was in the background or a wait took too long. Budgets are for phones; on an iPad, which shows more land, nothing is judged.

## Budgets that do not depend on the device: enforced now

Economy / Balanced / Full, the higher value of landscape and portrait, measured in the sim on 25 December 2026 in the window of an iPhone 16 Pro at its 3 pixels a point. **They say what the game needs today, not what an iPhone can take.** Warning: 10% more (small counts: 2 more on top). Limit: 25% more (4 more on top), as in the table.

The first budgets were measured at 1 pixel a point. At 3 they failed, until the 3D map chose the detail of buildings by points instead of pixels. Since then almost all values are the same as at 1. `late-near` is higher (Balanced 847 to 932, Full 945 to 1,130) because it now also counts at zoom 2.3 and 2.6, just past where the details begin; before, that peak was passed over.

The values of Full went up by a half and more later on the same day, **without the game drawing any more than before**. In Full the shadows are only drawn anew when something has moved, and that takes 100,000 to 600,000 triangles and 30 to 130 draw calls. Whether such a frame was among those counted was luck: in a simulator `strike` had 200 draw calls and portrait `turn-281` 311, and on desktop 149 and 205. Now shadows are always drawn while counting, and desktop has 313 in `turn-281`. While units, animals or the camera move, it is every other frame. After that the 3D map learned to draw many units with fewer calls, and the calls went down again, in `turn-281` to 188.

| Scene | Draw calls | limit | Triangles, thousands | limit | Shader switches | limit | Texture bindings | limit |
|---|---|---|---|---|---|---|---|---|
| `early` | 94 / 104 / 137 | 122 / 134 / 176 | 184 / 372 / 484 | 240 / 475 / 615 | 15 / 16 / 19 | 23 / 24 / 28 | 27 / 31 / 34 | 38 / 43 / 47 |
| `late-open` | 136 / 145 / 187 | 174 / 186 / 238 | 783 / 941 / 1,404 | 989 / 1,186 / 1,765 | 16 / 17 / 21 | 24 / 26 / 31 | 30 / 34 / 37 | 42 / 47 / 51 |
| `late-far` | 186 / 186 / 312 | 237 / 237 / 394 | 724 / 797 / 1,394 | 915 / 1,006 / 1,752 | 12 / 13 / 16 | 19 / 21 / 24 | 28 / 31 / 34 | 39 / 43 / 47 |
| `late-middle` | 143 / 156 / 205 | 183 / 199 / 261 | 930 / 1,183 / 1,724 | 1,172 / 1,489 / 2,165 | 16 / 17 / 21 | 24 / 26 / 31 | 31 / 34 / 37 | 43 / 47 / 51 |
| `late-near` | 135 / 132 / 208 | 173 / 169 / 264 | 726 / 932 / 1,740 | 918 / 1,175 / 2,185 | 15 / 16 / 19 | 23 / 24 / 28 | 28 / 31 / 34 | 39 / 43 / 47 |
| `late-zoom` | 183 / 182 / 274 | 233 / 232 / 347 | 794 / 937 / 1,446 | 1,002 / 1,181 / 1,818 | 16 / 17 / 21 | 24 / 26 / 31 | 31 / 35 / 38 | 43 / 48 / 52 |
| `screens` | 19 / 19 / 19 | 28 / 28 / 28 | 38 / 38 / 38 | 58 / 58 / 58 | 4 / 4 / 4 | 9 / 9 / 9 | 21 / 21 / 21 | 31 / 31 / 31 |
| `turn-281` | 137 / 145 / 188 | 176 / 186 / 239 | 771 / 929 / 1,381 | 974 / 1,171 / 1,736 | 16 / 17 / 21 | 24 / 26 / 31 | 30 / 34 / 37 | 42 / 47 / 51 |
| `turn-282` | 139 / 147 / 190 | 178 / 188 / 242 | 815 / 977 / 1,457 | 1,029 / 1,231 / 1,831 | 16 / 17 / 21 | 24 / 26 / 31 | 30 / 34 / 37 | 42 / 47 / 51 |
| `strike` | 136 / 150 / 195 | 174 / 192 / 248 | 797 / 993 / 1,486 | 1,006 / 1,251 / 1,868 | 16 / 17 / 21 | 24 / 26 / 31 | 30 / 34 / 37 | 42 / 47 / 51 |
| `stress` | 106 / 119 / 206 | 137 / 153 / 262 | 406 / 782 / 1,072 | 518 / 988 / 1,350 | 15 / 16 / 19 | 23 / 24 / 28 | 22 / 26 / 29 | 32 / 37 / 41 |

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

**By footprint** (simulator, Balanced, freshly started, 24 December 2026) it is less than the first figures said: 108 MB in the menu, 465 with the late game open, 598 close to its cities, 777 at most in turn 282, 737 after the largest new game. How the first figures were read is still not known; files mapped into memory, which a footprint leaves out, would explain the difference.

**A phone will show more than the simulator.** The game has 147 MB of textures on the GPU in the menu, and the simulator's footprint there is 108 MB in all. So it does not count them, or not all. An iPhone's GPU shares the memory of the processor, and what the app has there is expected to count. With the late game that is some 260 MB on top (textures, meshes, depth), not measured.

**One quality after the other** in one run the peaks were 751, 899 and 1,020 MB: Balanced 122 MB more than freshly started. What desktop says about it (Balanced four times in one run, `late-open` and `screens`, 1 pixel a point, 25 December 2026):

- **Kept once, then constant:** after the first round 21 MB more of textures on the GPU (182 to 203, then the same in rounds 2 to 4), and 10 to 20 MB of Java heap. Screens keep pictures they have shown. The same number of games, tiles and screens is alive in rounds 2 and 4.
- **A real leak, fixed:** every screen that was closed left the batch of its stage behind, some 100 KB of native memory, as much on the GPU and a shader program. `Stage.dispose` frees a batch only if it has made it itself, and `UncivStage` hands it one. Native buffers went 56.9, 58.9, 60.5 MB in rounds 2 to 4; now 55.0, 55.0, 54.9. It was so in normal play too, with every screen opened, and it comes from upstream. With 17 screens a round it explains 2 to 4 MB, not the 122.
- **The rest is not explained.** Likely from the code, but not shown on iOS: while a game is loaded the old one is still there (`UncivGame.loadGame` lets go of it only when the new one has been read), so there are two for a moment, and RoboVM's collector may keep the memory it has once taken. That would also happen in normal play, with every second game loaded.

`rounds=2` on the simulator tells: if `heapMB` is the same in both rounds and `heapTakenMB` is not, it is the collector; if both stay and the footprint grows, it is native memory.

### What is never freed

**Found on 25 December 2026.** In a simulator the game (build 81043f02) grew by some 90 MB with each of 19 runs in one process, from 811 to 2,440 MB. Two leaks were found on desktop and closed, both in the game and older than the benchmark:

- **Fonts.** Every new main menu sets a new skin, and that made a new font without freeing the old one: 5.3 MB on the GPU and 4 MB of native memory for each of its pages. One round of `early` and `screens` with the way back to the menu lost 7 pages, 65 MB. Now `FontPages` frees them once no Java object refers to the font any more; at once is not possible, as open screens still draw with it.
- **Screens.** Each that was closed left a mesh, a shader program and 100 KB behind, see above.

Whether that was all of the 90 MB is only known after a run on the Mac.

**The check.** With `rounds=4` or more the scene `at-rest` goes back to the main menu after each round and counts live meshes, shaders, framebuffers and textures, native buffers, GPU memory and, on iOS, the footprint (`... at rest` under `facts`). It is FAIL if one of them has grown after every round from the second on. `scripts/preflight.sh` does it with `scenes=early+screens`. With the font leak put back in it fails, as it should. Textures without a file are only counted when the game was launched with a benchmark, not from Options.

**Why `turn-281` and `turn-282` went over the warning for Java's heap (188 to 190 of 188 MB, 1 January 2027).** Compared by heap dumps with the last version without a warning. One step, not a leak: the seven remodelled natural wonders of that map kept their packed models (1.7 MB), and the small figures have somewhat larger shapes (0.7 MB). The rest is chance: the same build differs by 5 MB from run to run, and some 15 MB of the figure are not in use at all, as the collector counts an array of more than half a megabyte with the rest of its last region. What was taken out instead:

- The mesh of all small figures kept a second copy of itself only to close its gaps (5.8 MB in that game). It borrows one from `ArrayPool` now.
- A wonder keeps where its levels of detail are in the file, and reads one when it is needed.

Now 177 to 185 MB. The same turns played 4 times: 165, 164, 166, 166 MB. Seven turns in a row: 167 MB at the end. Close to the warning all the same, so whatever adds models there may bring it back.

**What desktop has after 4 rounds of `scenes=leaks`**, 20 games loaded and 44 screens opened in each: the same number of all objects from round 2 on, and a process of 2,869, 2,920 and 2,914 MB. For that Java's heap has to have a fixed size and the C library must not keep what is freed:

```bash
MALLOC_MMAP_THRESHOLD_=131072 MALLOC_TRIM_THRESHOLD_=131072 MALLOC_ARENA_MAX=2 BENCHMARK_JAVA="-Xms2g -XX:+AlwaysPreTouch" \
    BENCHMARK_SCALE=1 scripts/benchmark.sh landscape balanced,scenes=leaks,rounds=4
```

**On the Mac** `scenes=leaks` tells for each thing how much more memory the system counts after doing it 3 to 20 times. That shows what MetalANGLE or RoboVM's collector does not give back, which nothing here can. "batch of a screen, kept" is what each closed screen used to cost.

### What Java's collector does on iOS

Read from the compiled libraries of RoboVM 2.3.26 (`robovm-dist-2.3.26-nocompiler.tar.gz` from Maven, `lib/vm/ios/arm64/libgc.a`, `librobovm-core.a` and `librobovm-rt.a`), with `llvm-nm` and `llvm-objdump`, and confirmed in its source (tag `robovm-2.3.26`, paths from `compiler/vm`). The source of the collector itself is another repository (`mobivm/bdwgc`, commit c1e98502) and was not looked at.

| Question | Answer | From |
|---|---|---|
| Which collector | Boehm-Demers-Weiser 7.5.0. Never moves an object | `_GC_version` = 0x70500 |
| Does it give memory back | **Yes.** Compiled with it, on by default, and with every explicit collection | `CMakeLists.txt` 258 (`GC_FORCE_UNMAP_ON_GCOLLECT`) and 267 (`--enable-munmap=1`); `_munmap`, `GC_unmap` (`mmap` without access); `GC_unmap_threshold` = 1, `GC_force_unmap_on_gcollect` = 1 |
| But only what | whole pages of the system, 16 KB on an iPhone, while the collector works with blocks of 4 KB. What is free in smaller pieces between blocks in use stays with the app | `GC_unmap_start` and `GC_unmap_end` round to `GC_page_size`; `GC_find_header` shifts by 12 |
| What does `System.gc()` do | a full collection, at once | `Runtime.gc` > `rvmGCCollect` > `GC_gcollect`, `core/src/memory.c` 1154 |
| What is `heapTakenMB` | taken and not given back: `totalMemory()` = `GC_heapsize - GC_unmapped_bytes` | `rvmGetTotalMemory`, `GC_get_heap_size` |
| When does it collect by itself | when, since the last time, about a third of the heap has been handed out | `GC_free_space_divisor` = 3 |
| What is a `WeakReference` | the collector's own way to finalize, put on **what it points to**. When that dies, it and all it refers to stay for **two** collections and go with the third: the first clears the references and registers it anew, the second finds none left | `core/src/memory.c` 714 to 852, the second time in 773; `Reference.register` > `rvmRegisterReference` > `GC_register_finalizer_no_order`; `GC_set_java_finalization(1)` in `initGC` |
| And `finalize()` | later still: a thread of its own (`FinalizerDaemon`) has to call it first, and until then everything is held (`FinalizerReference.zombie`) | `_finalizeObject`, `java/lang/ref/FinalizerReference.class` |
| When are they told | at the end of every collection, on the thread that asked for it | `GC_try_to_collect_general` > `GC_notify_or_invoke_finalizers` |
| Where does it look for what is in use | in the stacks of all threads, also those of the system, without knowing what is a reference and what is left over from before | `CMakeLists.txt` 258 (`GC_DISCOVER_TASK_THREADS`), `core/src/memory.c` 501 to 512; `GC_pthread_create`, `GC_register_my_thread`, `GC_get_stack_base`; that is how this collector works |
| What can be set from Java | `org.robovm.rt.GC`: `setFreeSpaceDivisor`, `setMaxRetries`, `setTimeLimit`, `setDontExpand`, `collectALittle`, and counters | `robovm-rt-2.3.26.jar` |
| What can be set from outside | the environment: `GC_FREE_SPACE_DIVISOR`, `GC_INITIAL_HEAP_SIZE`, `GC_MAXIMUM_HEAP_SIZE`, `GC_UNMAP_THRESHOLD`, `GC_FORCE_UNMAP_ON_GCOLLECT`, `GC_PRINT_STATS` and more; in a simulator with `SIMCTL_CHILD_` before the name | strings in `libgc.a` |

**What the soak of 25 December 2026 says** (19 runs in one process, build cf3753a2; `claude/mac-sim-evidence`, `pass3/B`): Java had taken 502 MB after the first run and 968 after the last, with 417 and 540 in use. So what is taken and free went from 85 to 428 MB although every figure was read after two full collections, in 46,000 separate regions. The collector does give back what it can; the rest is **in pieces too small to give back**. That is an inference from these figures and the table above. In the menu 110 MB were in use at the start of runs 3, 8, 12 and 13, and 366 to 494 at that of the other 14 after the first: there a dead game had survived two collections.

**Why dead games survive** (from the same results; the cause is an inference, the times are not). In the run with `rounds=6` what was in use fell in the middle of scenes that load nothing: from 494 to 408 and 322 MB in `late-middle` and `late-near` of the second round, from 528 to 347 in `late-middle` of the third. So something let go after a time. A thread of our pools that has nothing to do ended after 60 seconds; until then its stack still has what it worked on last: the game that was loaded, or the turn. Two collections in a row do not help against that.

The `WeakReference`s add to it: `EventBus` holds its listeners by them, these refer to their screens, and the screens to the game. So every world screen that dies outlives two collections, and only two were made before memory was read.

**What was done about it:**

- **Less garbage.** One run of the benchmark on desktop went through 5,744 MB, now about 4,100; `UnitMovement.getShortestPath` made a map of objects for every tile it looked at only to take its keys (1,061 MB, now some 150, with the same result in the same order: `ReachableTilesTests`). Arrays of 1 MB and more for building meshes went from 253 MB to 91: `ArrayPool` keeps more, and does not give large ones to small writers. `allocatedMB` in the results counts from the start of the game.
- **An iPhone allocates more for the same game, and it is real.** Pass 4 counted some 10,200 MB for each round on iOS against 4,100 on desktop. RoboVM has none of the ways in which desktop Java saves memory: it makes objects that never leave a function, uses 8 bytes for a reference and 2 for a letter. Desktop Java without those (`BENCHMARK_JAVA="-XX:-DoEscapeAnalysis -XX:-UseCompressedOops -XX:-UseCompressedClassPointers -XX:-CompactStrings"`) goes through 6,630 MB instead of 4,323. The rest: 150 frames for each camera path instead of 10, and probably how the collector rounds sizes up (not measured).
- **Less garbage in the computers' turn**, found with those options. In the scene `turn-282` with its loading, sampled, the turn went from 2,369 MB to 1,408: a search for a path keeps its lists and maps for the next one (`getShortestPath` 402 to 79 MB, `getDistanceToTiles` 106 to none), a `UniqueMap` without typed uniques makes no array for all 750 types (114 MB), and no objects are made for distances around the world, for uniques that are not there or to rank civs by force. The computers' moves are not the same in each run, so a tenth more or less means nothing. The paths are the same: `ReachableTilesTests` holds the result of the old code. What is left is spread thin: the largest place in the turn is 2% of everything.
- **Threads end after 1 second without work** instead of 60, on iOS only (`Dispatcher.setIdleSeconds`).
- **Collecting when it helps** (`MemoryCare`, on iOS only): 4 frames after another game or the main menu is there, and three times from 2.5 seconds on, when those threads have ended, as what `WeakReference`s point to takes three; and when the system says memory is short. Not after a turn. `collectionsAskedFor` and `longestCollectionMillis` are in the results. `UNCIV_COLLECT=0` in the environment switches it off, to compare.
- **Not done:** a limit for the heap (`GC_MAXIMUM_HEAP_SIZE`). Beyond it the game would end with an OutOfMemoryError, with memory to spare. And no other divisor yet: more frequent collections keep the heap smaller but each takes time, and how much only a phone can tell. It can be tried without building.

**Large arrays that are made and thrown away**, in one run of the benchmark on desktop, those of 1 MB and more. With a collector that never moves anything each needs a hole of its size:

| | How many, MB in all |
|---|---|
| Vertices of buildings (`BuildingBatch` in `MeshWriter`) | 34, 56 (before: 124, 212) |
| Vertices of plants, props (`PropBuilder` in `MeshWriter`) | 32, 35 (before: 35, 41) |
| The late save, unzipped and as text (`UncivFiles.gameInfoFromString`) | 7, 32 with the one load |
| Pictures read ahead (`MapPreloader`), with each load while there is no map | 6, 13 |
| Crowds (`Crowd.place`, `closeRanks`) | 12, 18 |
| `FogTexture`, `ShadowMask`, with each game, by the size of the map | 7, 17 |
| Unit models (`PackedModel.block`) | 9, 9 |

**What is it that is still in use?** RoboVM can say by class, at every collection: how many there are and how many of them were found alive by the one before (`logGcHeapStats` in its `memory.c`). It writes a lot and slows everything down, so not together with anything that is measured:

```bash
SKIP_BUILD=1 scripts/ios-sim.sh -rvm:EnableGCHeapStats --benchmark=balanced,rounds=2,scenes=late-open 2>&1 | tee heap.log
grep -A24 "sorted by live size" heap.log | tail -25     # the last one: at rest in the menu
```

**What the peak is made of** is in the results of each scene: `footprintPeakMB`, and at that moment `heapTakenAtPeakMB` and `outsideJavaAtPeakMB`. In pass 4 what is outside of Java was the same at the end of every scene in round 1 and round 6, 210 to 240 MB. So the growing peak is Java's: garbage that piles up between two collections.

**How often to collect** (`GC_FREE_SPACE_DIVISOR`, pass 4, six rounds, one run of each): 8 instead of 3 took 110 MB less at rest and 150 MB less at the peak, and grew as fast. It collected 811 times instead of 481; the computers' turns took 2 to 7% longer, and the map stuttered more while waiting for them (1 frame in 20 over 29 to 33 ms instead of 21). **It stays at 3**: it does not cure the growth, 1 GB is far from any limit that was reported, and the stutter would be there in every turn. To be looked at again if memory still grows with the version that lets go of dead games, or if the phone's `availableMB` is small.

**`rounds=4` or more on iOS** now judges `heapTakenMB` (the collector) and `outsideJavaMB` (footprint without it: everybody else) apart: FAIL if one grows with every round, by 15 and 10 MB or more.

**How much may the game take on the iPhone 16 Pro?** Not known. Apple names no figure, only [`os_proc_available_memory`](https://developer.apple.com/documentation/os/os_proc_available_memory.md) to ask for what is left. In Apple's forum somebody measured [about 6 GB](https://developer.apple.com/forums/thread/834805) on Pro iPhones, and somebody else a fall [from 6 to 3 GB](https://developer.apple.com/forums/thread/826325) with a new system on an iPad with 8 GB. So 1 GB is probably far from the limit, but `availableMB` on the phone has to tell; it is in the results there.

**The next run on a simulator answers more.** Started with `--benchmark` (not from Options, as counting has to begin with the first texture), the result has under `device` the figures of the menu, named `... at start`, and `executableMB`; under `facts` of each scene the same as in this table, with `heapTakenMB` for all Java has taken from the system. And the footprint. As a simulator's app is a process of the Mac, the Mac can take it apart (UNTESTED):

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
| Refresh rate | up to 120 a second, which the game asks for (`IOSLauncher`) |
| Memory | 8 GB. How much of it iOS leaves to one app is not published and changes with its version |

Sizes and insets are from [Use Your Loaf](https://useyourloaf.com/blog/iphone-16-screen-sizes/), not from the phone. `scripts/benchmark.sh` uses them; `scripts/ui-sim.sh start` shows the game in them.

**No figure here has been measured on an iPhone, so none is given and nothing is judged.** At 120 frames a second a frame has 8.3 ms; that is arithmetic, not a measurement.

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
| Memory the system counts, any scene | `facts.footprintMBEnd` | to be calibrated | to be calibrated |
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
| Fights and strikes shown | none on one platform: 2 in turn 281, 8 in turn 282 (none on desktop with the replay cut short). The strike is always one. Fights are not guaranteed, see [Performance.md](Performance.md#why-the-same-turn-does-not-always-come-out-the-same) |
| `stress` | 4% of the triangles, 3 of 120 draw calls: another game each time, see "Scenes" |

**Pixels per point matter.** The counts are the same with one and two, and an earlier version of this page took that to hold for three. It does not: see "The screen's pixels".

Running only some of the scenes gives the same as running all.

## The screen's pixels

The first run in a simulator with a real iPhone screen (24 December 2026, 3 pixels a point) had 1,338,000 triangles in `late-near` and 1,475,000 in `late-zoom`, where the desktop at 1 pixel a point had 847,000 and 937,000. At 3 pixels a point the desktop has 1,338,761 and 1,475,203. So `scripts/benchmark.sh` and the preflight now run at 3, which takes about three times as long. After the map was changed it has 932,226 and 936,666.

Every place in `core/` that goes by the pixels the screen really has:

| Where | What it decides |
|---|---|
| `Map3DScene.isFar`, **until 25 December 2026** (62 pixels for a unit of the world) | **counts**: detailed or simple buildings, on the map, in the shadow map, and how many chimneys smoke. The reason for the difference above. Now `chooseDetailed` goes by points of a phone (`Map3DCamera.pointsPerUnit`) and has a limit for all of them together |
| `Map3DScene`, `u_asphalt` (32 to 60 pixels) | looks only: how strongly lines on roads show |
| `Map3DView.drawScene`, `StillView.make` | memory: size of the picture buffer, 8 bytes a pixel |
| `Minimap` | memory: size of its picture |
| `HdpiUtils.toBackBuffer...`, `LoadingScreen` | places on the screen, no detail |

By points, so the same on any density: `ThemeBackdrop`, `BaseScreen`, `FontRulesetIcons` (its buffer to draw icons in). Everything else goes by the zoom, by units of the interface or by fixed numbers, as units, crowds, plants, names and the far view do.

One difference to a phone is left: the window of the sim has as many points as pixels. The three places of the last sentence but one see 2622 points there and 874 on the phone.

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

## What a frame asks of the phone, counted on desktop

- `BENCHMARK_JAVA="-Dunciv.traceGl=<file>" scripts/benchmark.sh ...` writes a line for each frame: calls by name, and its render passes with what each loads from memory and stores for nothing.
- With `-Dunciv.traceGlPixels=true` as well: how many screens full of pixels each shader has painted.
- `BENCHMARK_JAVA="-Dunciv.skipDraws=true"` paints nothing, so `processor...` is the processor's part alone and the run is quick: four scenes with 600 frames for each path take 40 seconds.
