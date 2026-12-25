# Mac simulator pass 3 (commit cf3753a2c)

iOS Simulator 26.5, iPhone 17 Pro and iPhone 17 (both 402x874 pt, 3x), on a Mac. Frame times are Mac GPU numbers and say
nothing about phones. No part was run on a phone. "Economy" in a file name: that picture was taken in Economy quality.

## A. Benchmarks
| Run | Verdict | Fails / warnings | Peak MB |
|---|---|---|---|
| rounds=6 (654 s) | FAIL, 77 pass / 1 fail | at rest, footprint grows each round from 2 on: 811.8, 887.6, 949.2, 999.7, 1035.7 | 1203 |
| scenes=leaks | PASS | none | 697 |
| all, landscape (315 s) | FAIL, 35 / 1 | strike Full: 200 draw calls (limit 197); triangles 1,491,356 (warn 1,325,000, limit 1,510,000) | 1052 |
| all, portrait (293 s) | FAIL, 35 / 1 | turn-281 Full: 311 draw calls (limit 261) | 921 |

At rest, rounds 1-6: footprint 701 / 812 / 888 / 949 / 1000 / 1036; heap taken 504 / 591 / 659 / 714 / 763 / 792;
heap in use 363 / 403 / 426 / 444 / 473 / 460. Meshes, shaders, framebuffers and native buffers constant; textures 50, then 54.

## B. Soak: 19 Balanced runs in one process
Full table in `B/soak-table.txt`, the game's own figures in `B/json-facts.csv`.
Peak 796 -> 1813 MB (+56 per run, still a straight line). Resting 710 -> 1267 MB (+31 per run; +18 over runs 10-19).
All of the growth is in untagged VM regions: 908 -> 949 -> 1131 MB after runs 7, 12, 19 (33,121 -> 46,628 regions).
malloc stays at 86 MB, and heap classes do not grow (OALAudioTrack gains one object per run, a tiny leak).
Java heap taken at the end of a run: 502 -> 968 MB; in use 417 -> 540 MB, falling to about 110 MB after some collections.
Inference: the collector takes heap for each run's garbage and does not give it back; not live objects piling up.

## C. Normal play: load, 2 turns, main menu, other save, 8 cycles (Balanced)
Menu footprint: 695, 678, 792, 779, 875, 838, 902, 876 MB (116 before the first load). Highest peak 1015 MB.
`cycles-economy*` is a first run that was in Economy by mistake.

## D. Pictures: see file names. E. Results in `E/results.txt`.
`D/pinch-2x-in-then-out.jpg`: two fingers sent through the simulator, from the top: before, 2x in, back out.
