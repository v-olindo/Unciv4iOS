# Mac playtest 1

Commit `81043f022`, iPhone 17 Pro and iPhone 17 Pro Max simulators, iOS 26.5, 2026-12-24/25.
Parts A, B and E are done, C mostly, D partly. No app or simulator crash; the 17 Pro simulator stayed up about 95 minutes.
All numbers are from a **simulator**. Frame times were not assessed, and nothing here says how a real iPhone performs.

## Findings, most serious first

1. **Memory grows with every benchmark run in one process** (`B/summary.txt`, `B/footprint-end.txt`). See part B.
2. **Rotating with Options open breaks the panel** (`C/05-menu-portrait.jpg`). Going landscape to portrait keeps the landscape width: dropdowns and "Run benchmark" are off-screen, and labels cross the frame. Reopening fixes it (`C/07-options-portrait-fresh.jpg`).
3. **The document-picker test is outdated** (`C/picker-stuck.jpg`). `UncivDocumentPickerTests.swift`, about line 30, taps (0.37, 0.63) for "Load game", which is now "Mods".
4. **White shards on cliff faces inside the city selection ring**, close up (`C/29-pinch-in-land.jpg`, `C/30-pan-land.jpg`). Inferred cause: the ring is stretched down steep sides.
5. **A patch of grass texture on a mountain face** (`C/30-pan-land.jpg`).
6. **A tutorial tip covers the "We have encountered…" bubble** (`C/25-turn3-portrait.jpg`) and part of the starting land (`D/06-map-land.jpg`).
7. Minor:
   - The America card's last line is cut off in landscape (`D/03-newgame-land.jpg`). Whether the card scrolls was not checked.
   - Unexplored parchment visibly repeats when zoomed out (`C/23-pinch-out-portrait.jpg`).
   - The version text touches the menu icons in portrait (`C/06-menu-portrait.jpg`).
   - Options slider +/- buttons are about 14 pt; the project rule is 44 pt (`C/07-options-portrait-fresh.jpg`).
   - The Load game list is blank, with no "no saves" text (`E/10-load.jpg`).

## A. Portrait benchmark: done

`--benchmark=all,portrait` finished in 276 s: 11 FAIL, 2 WARN, 20 PASS. No exception or shader error, only the known `GL_INVALID_ENUM` at start.

| Highest value | Economy | Balanced | Full |
|---|---|---|---|
| Draw calls | 194 | 215 | 335 (`turn-281`, limit 261) |
| Triangles | 806,196 | 1,601,452 | 2,489,581 (`turn-281`, limit 1,736,250) |
| 3D textures, MB | 23.4 | 30.1 | 54.1 |

- Balanced and Full both fail triangles in `late-open`, `late-middle`, `late-near`, `turn-281` and `turn-282`.
- The "screens" anomaly hit Economy here (422,626 triangles, limit 57,500) and Balanced in all 19 Balanced-only runs (807,641). Inferred: it follows the first quality of a run.
- Peak footprint: 1,021 MB (`turn-282` Full). Every failure and the peak per scene: `A/summary.txt`.
- `A/shots/tNNNs.jpg` were taken NNN seconds after launch, about every 10 s; `A/sheet1.jpg` and `A/sheet2.jpg` are overviews. The results screen (`A/portrait-all-results.jpg`) turns back to landscape, so it was not seen in portrait.

## B. Soak: done

19 Balanced landscape runs in one process, 44 minutes, started from Options > Advanced > Full benchmark because there is no repeat option. Footprint in MB:

| Run | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Peak | 811 | 857 | 942 | 1094 | 1195 | 1277 | 1374 | 1491 | 1562 | 1642 |
| Resting in menu | 729 | 822 | 912 | 1003 | 1119 | 1149 | 1239 | 1325 | 1356 | 1385 |

| Run | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 |
|---|---|---|---|---|---|---|---|---|---|
| Peak | 1722 | 1811 | 1928 | 2018 | 2111 | 2190 | 2291 | 2355 | 2440 |
| Resting in menu | 1408 | 1479 | 1573 | 1560 | 1731 | 1765 | 1931 | 1907 | 1852 |

- The peak grows by about 90 MB a run. Left idle on the results screen after part A, footprint stayed flat for 22 minutes.
- At the end: 1,158 MB untagged and 564 MB large mallocs. Java heap in `early` was mostly 142-164 MB from run 4 on, with spikes. Inferred: the growth is mainly native.
- A memory warning afterwards freed 183 MB (1,851 to 1,669).
- No crash report, and nothing about the app in the system log.
- Part D and a build ran alongside runs 1-2, and about 20 s of samples are missing in run 2.
- The earlier unexplained simulator shutdown was not reproduced. `~/Library/Logs/CoreSimulator/CoreSimulator.log` names who asks for a shutdown: during this soak a different simulator (iPhone 16) was shut down by a `simctl` call that was not this session's.

## C. Touch play on the 17 Pro: mostly done

- `testLaunchesInstalledApplication` passes (3.0 s), `testStableIdentifierProbe` passes (5.0 s), `testPersistentActions` works.
- `testCustomLocationLoadAndSavePickerRecovery` never reached `LoadGameScreen`, then hung for over 6 minutes collecting its snapshot, so it was stopped by hand (`logs/picker-test-trimmed.log`). `testActions` was not run.
- The driver has tap, double tap, press, drag, text and rotation, but **no pinch**. Pinch was done with the desktop app's simulator tool. The driver also works on the normal build.
- Played: new game, city, unit move, 5 turns, city, tech, policy and Overview screens, pinch and pan, in both orientations (new game and unit move portrait only on this phone). Nothing sat under the Dynamic Island.

## D. iPhone 17 Pro Max: partly done

Landscape from first launch to turn 4 matches the 17 Pro (`D/01`-`D/23`). The desktop app's access request for this device was not answered, so testing stopped there. The owner must allow it in the iOS Simulator panel.

## E. Lifecycle on the 17 Pro: done

- Background for 8 s and return, a memory warning, and rotation kept the map and game (`E/1-before.jpg`, `E/3-back.jpg`, `E/4-memwarn.jpg`, `E/5-landright.jpg`).
- A kill 3 s after ending a turn resumed at turn 6 (`E/6-turn6.jpg`, `E/8-resumed.jpg`).
- The file picker opens and cancels properly (`E/12-picker.jpg`, `E/13-picker-cancelled.jpg`).

## Commands that worked

```bash
./gradlew --no-configuration-cache :ios:launchIPhoneSimulator -Probovm.arch=arm64 -Probovm.device.name="iPhone 17 Pro" -Probovm.sdk.version=26.5 -PiosSkipSigning=true   # add -PiosUiTestBuild=true for the test build
xcrun simctl install <UDID> ios/build/default/robovm.tmp/UncivIOSPOC.app
xcrun simctl launch --console-pty --terminate-running-process <UDID> com.aishuati.unciv --benchmark=all,portrait
footprint -p <pid> -f bytes
xcodebuild -project ios-uitests/UncivUITests.xcodeproj -scheme UncivUITests -destination "platform=iOS Simulator,id=<UDID>" -derivedDataPath <dir> build-for-testing
xcodebuild -project ios-uitests/UncivUITests.xcodeproj -scheme UncivUITests -destination "platform=iOS Simulator,id=<UDID>" -derivedDataPath <dir> -parallel-testing-enabled NO -only-testing:UncivUITests/UncivGameplayDriverTests/testPersistentActions test-without-building
idb simulate-memory-warning --udid <UDID>
```

The Gradle command builds the app, but its launch step fails ("Unable to find application named 'Simulator'"); install the app with `simctl` instead. `idb ui tap` fails (SimulatorKit missing).

## Not checked

Pro Max portrait, pinch and pan; importing or exporting a real save; rotation with other popups open; an unsaved mid-turn move before a kill; sound by ear; memory growth in normal play; any real iPhone.

## Left out of this folder

Full logs, the `vmmap` listing, the hang sample, the helper scripts, and two pictures of iOS itself (home screen and Settings). No video was recorded.
