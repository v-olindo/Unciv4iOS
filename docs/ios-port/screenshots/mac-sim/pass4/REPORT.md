# Mac simulator pass 4 (commit 1b83e82fc, app 4.22.5)

iOS Simulator 26.5, on a Mac: iPhone 17 Pro (A, B), iPhone 17 (C, D), iPhone 17 Pro Max (F). Nothing was run on a phone.
Every frame time is a Mac GPU number ("simulator") and says nothing about phones. MB of footprint sampled each second.

## Verdict on memory: BETTER, NOT FIXED
Resting memory is lower than in pass 3 (after 19 runs 1132 MB, was 1267) but still grows with every run.
The peak also grows: +48 MB per run (was +57) up to 1671 MB (was 1813). Peaks were higher than pass 3's in the first 7 runs and only clearly lower from run 15 on.
Live data is constant (225 MB after rounds 1 and 2 of the gc run, constant object counts). What grows is free room
scattered inside the Java heap and the number of memory regions, so inference: fragmentation, not a leak of objects.

## A. Benchmarks (simulator)
| | 1 default | 2 UNCIV_COLLECT=0 | 3 divisor 8 |
|---|---|---|---|
| Finished, verdict | yes, FAIL | yes, PASS (barely) | yes, FAIL |
| Fail | at rest, heapTakenMB grows every round, 512.1 to 671.1 | none; last step 672.4 to 683.0 is below the 15 MB threshold | same check, 437.4 to 577.8 |
| Seconds | 699.9 | 697.4 | 698.1 |
| Peak footprint | 1065.0 | 1083.4 | 917.3 |
| At rest, rounds 1-6: footprint | 669 729 753 804 869 903 | 662 744 800 878 903 917 | 576 640 666 700 749 793 |
| heapTakenMB | 472 512 534 581 638 671 | 468 526 578 649 672 683 | 393 437 459 491 537 578 |
| heapMB | 379 407 410 433 441 458 | 373 415 438 461 463 461 | 338 351 358 373 404 426 |
| outsideJavaMB | 197 217 219 223 232 232 | 194 218 222 229 230 234 | 182 203 206 209 212 215 |
| collectionsAskedFor | 4 8 12 16 20 24 | none | 4 8 12 16 20 24 |
| longestCollectionMillis, first and last round | 38.0, 49.4 | - | 33.3, 42.7 |
| allocatedMB, first and last round | 10337, 61906 | 10338, 61893 | 10321, 61934 |
| collections in all | 481 | 443 | 811 |
| freeSpaceDivisor | 3 | 3 | 8 |
| frame p95 ms: late-middle / late-far / late-zoom | 25.7 / 21.4 / 28.4 | 25.9 / 21.5 / 27.3 | 25.9 / 21.5 / 28.1 |
| frame p95 ms while waiting, turn 281 / 282 | 20.9 / 20.7 | 20.5 / 21.1 | 28.9 / 33.1 |
| computers' turn ms, 281 / 282 | 4728 / 5098 | 4602 / 5083 | 4834 / 5464 |

Live objects at rest are the same in all three: 4 meshes, 6 shaders, 1 framebuffer, 50 then 54 textures, 0.3 MB of native buffers.
Pass 3, rounds 1-6: 701 812 888 949 1000 1036, peak 1203.
- **Do SIMCTL_CHILD_ variables reach the collector? YES**: divisor 8 is reported in run 3, no collections were asked for in run 2.
- Collecting at safe points: almost no benefit (903 against 917 MB at rest), no measurable cost. One run of each only.
- Divisor 8: about 110 MB less at rest and 150 MB less at the peak, but it grows as fast. The cost is in the computers' turn
  (2-7% longer, p95 21 to 29-33 ms); panning and zooming cost nothing.
- About 10,200 MB allocated per round, against about 4,100 on desktop in Benchmark.md. Perhaps counted differently; a lead only.

Run 4 (gc log, 2 rounds): PASS. 220 collections, median 158 ms, longest 270, 32.5 s in all; I was building at the same time, so
these times are too long. At rest after round 1: heap 466 MB, 224 in use, 242 free inside, 93 unmapped. After round 2:
508, 225, 283, 125. In the menu at the start 19 MB were in use, so some 205 MB outlive the way back to the menu (cause not found).

Runs 5 and 6 (all qualities): PASS, no FAIL and no WARN; 335.7 s, peak 905.6 MB, and 309.9 s, peak 923.7 MB.
| Highest | Economy | Balanced | Full |
|---|---|---|---|
| Landscape: draw calls | 186 | 186 | 312 |
| Landscape: triangles | 930,533 | 1,181,892 | 1,740,074 |
| Portrait: draw calls | 172 | 170 | 223 |
| Portrait: triangles | 788,129 | 1,010,514 | 1,656,661 |
| 3D textures, MB | 23.4 | 30.1 | 54.1 |

turn-282: strikesSeen 1, strikesShown 1 in every quality of every run. Full now always counts the frame that draws the shadows
and its limits were raised, so its figures cannot be compared with pass 3.

## B. Soak: 19 Balanced runs in one process, from Options > Advanced > Full benchmark
No crash; all 19 verdicts PASS. MB, peak within the run and at rest in the menu after it:
| Run | Peak | Pass 3 | At rest | Pass 3 | | Run | Peak | Pass 3 | At rest | Pass 3 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 810.2 | 796.0 | 699.0 | 709.7 | | 11 | 1376.1 | 1359.1 | 976.6 | 1090.1 |
| 2 | 906.0 | 848.0 | 760.1 | 811.1 | | 12 | 1414.8 | 1392.2 | 1070.6 | 1085.0 |
| 3 | 948.6 | 918.7 | 742.4 | 910.7 | | 13 | 1465.0 | 1442.6 | 1053.7 | 1144.4 |
| 4 | 1041.5 | 997.0 | 836.2 | 900.1 | | 14 | 1501.3 | 1513.6 | 1047.7 | 1142.1 |
| 5 | 1124.2 | 1036.5 | 881.8 | 950.6 | | 15 | 1547.3 | 1584.3 | 1100.1 | 1159.6 |
| 6 | 1152.1 | 1103.6 | 930.3 | 1035.5 | | 16 | 1586.4 | 1638.9 | 1092.9 | 1200.3 |
| 7 | 1239.7 | 1196.2 | 945.5 | 1045.1 | | 17 | 1627.7 | 1692.5 | 1068.2 | 1211.1 |
| 8 | 1199.9 | 1240.2 | 950.2 | 1026.3 | | 18 | 1645.1 | 1768.7 | 1076.1 | 1275.9 |
| 9 | 1296.4 | 1282.5 | 949.6 | 1085.5 | | 19 | 1671.3 | 1812.8 | 1132.4 | 1267.4 |
| 10 | 1308.8 | 1324.9 | 960.8 | 1108.0 | |  |  |  |  |  |

| Growth, MB per run | Pass 4 | Pass 3 |
|---|---|---|
| Peak, all runs / runs 10-19 | +47.8 / +40.3 | +56.5 / +54.2 |
| At rest, all runs / runs 10-19 | +24.1 / +19.1 | +31.0 / +17.7 |
| At rest, fitted line, all / 10-19 | +21.8 / +14.5 | +25.5 / +21.5 |

(First to last run unless "fitted line" is said. Resting values jump by up to 95 MB, so the figures for runs 10-19 are rough.)
| Untagged VM after run | 7 | 12 | 19 |
|---|---|---|---|
| Pass 4, MB and regions | 813, 31,633 | 939, 37,033 | 1001, 45,976 |
| Pass 3, MB and regions | 908, 33,121 | 949, 35,576 | 1131, 46,628 |

The game's own figures (`B/facts.txt`): heapMB levels off (highest 530-574 MB from run 9 on), heap taken at the start of a run levels off
near 820-845 MB from run 14 on, but the unmapped room inside the heap still grows, 95 to 540 MB. The peak therefore grows
faster than the Java heap does; what fills the rest at the peak was not found.
A first soak was stopped after one run, because my tap opened Mods instead of Options; it is not used.

## C. Normal play (iPhone 17, Balanced)
8 cycles of load, 2 turns, menu: 112 MB before, then 702 634 760 691 794 728 817 771; highest peak 944 sampled (948 by the system).
Pass 3: 695 678 792 779 875 838 902 876, peak 1015. Better, still growing.
20 turns in one game, footprint after each turn:
- Late save: 440 at the start; 601 718 752 770 787 789 788 788 782 824 864 871 898 912 886 888 898 890 908 896; highest 927.
- Early save: 183 at the start; 216 221 228 231 236 250 258 259 264 265 263 263 260 260 261 268 269 278 278 283.

Within one game it grows, but not without end in these 20 turns: the late game levels off from about turn 13, the early game gains
about 2 MB per turn after turn 9. `turns-early-partial*` is a first try that my script ended at a trade offer after turn 8.
No crash and no memory error. Each start logs one handled "OGG audio is unavailable in this build" music error.

## D. By touch (iPhone 17, UI-test build of the same commit)
| Check | Result |
|---|---|
| Rotation with Options open | PASS both ways; frame, tabs and close button stay inside. Small flaw: a rotated window is less tall than a fresh one (landscape about 75% against 84%, portrait 71% against 78%) |
| Load game without saves | PASS both ways: "No saved games yet" and Back |
| Settler lens | PASS at three zooms and in portrait; no stripes on mountains |
| Houses cross-fade on zoom | PASS: about 0.3 s, no flicker or double image in the 30 fps frames |
| Selection ring on steep hills | PASS on two hills, both ways |
| Many units on Full | PASS both ways (`units-full-*`; `units-balanced-wide` is Balanced) |
| App version | PASS: 4.22.5 in the plist, the build and the menu |

Also seen: with the Lenses menu open the zoom buttons move up over the notifications; rotating turns the settler lens off and drops the selected tile.

## E. Signing rehearsal: PASS, nothing installed on a phone
- One Apple Development identity with its private key, and one Apple Distribution. The certificate runs until June 2027.
- An Xcode-managed wildcard development profile covers the game's bundle id, runs until 2027-12-19 and includes one device.
- That device is a paired iPhone 16 Pro (iOS 27.3, Developer Mode on), available over the local network.
- `./gradlew :ios:createIPA -Probovm.arch=arm64 -Probovm.archs=arm64 -PiosSkipSigning=false -PteamID=<TEAM>` succeeded in 88 s
  with a warm cache: IPA 130,283,208 bytes, arm64, min iOS 15.0. `codesign --verify --deep --strict` is clean; get-task-allow is true.
- `iosSkipSigning` is true by default, so the flag is needed. No step in Xcode is left.
- Left for the owner: unlock and connect the phone, then run the same command with `:ios:launchIOSDevice` in place of
  `:ios:createIPA`. That installs and starts the app. Not tried.

## F. iPhone 17 Pro Max, portrait: PASS
Fresh install, language picker, menu, new game, Options, Load game, world, tech tree, overview, city, rename with the keyboard up:
all inside the safe area, nothing cut off. A fresh install starts in "Landscape (fixed)" even with the phone upright.
I set portrait in the settings file, not through the drop-down.

## Not checked
A phone; frame times, heat or battery there; installing or starting the signed app; sound; largest free block in the heap (not in the log);
each setting of A more than once; Mods, multiplayer and the map editor; end turn, combat and the lenses on the Pro Max.
