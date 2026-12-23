# Next Turn on big maps

Measured on the desktop JVM in the cloud container (4 cores). **A phone runs AOT-compiled code and is slower;
nothing here was measured on a device.**

Save used: Huge (radius 40), 12 major civs, 24 city-states, turn 250, 101 cities, 700 units, 2.1 MB of JSON,
made headless by AI-only simulation. Medians of 5 runs after 3 warm-ups.

| Phase of one turn | ms |
|---|---|
| clone the game | 5 |
| `setTransients` on the clone | 96 |
| `GameInfo.nextTurn` | 920 |
| checksum + preview for upload (single player, removed) | 29 |
| autosave, after the turn and off the render thread: clone | 5 |
| autosave: serialize, gzip, write | 44 |

Inside `nextTurn` (one instrumented run): AI turns about 69%, start of turn (mostly cities) about 17%,
end of turn and the final update of the player's view about 10% each (they overlap with the former).
In a Flight Recorder sample AI unit pathfinding is the largest single part
(`UnitMovement.getMovementToTilesAtPosition`, 26% of samples). Changing it would change AI decisions.

Screen: the world screen of the next turn took about 30 ms to build in the sim after the first one (840 ms).
The 3D scene is kept for the game and only changed tiles are rebuilt.

The same turn took 4.8 s in the sim, where software rendering of the 3D map shares the CPU with the AI.
How much the ambient animation costs the turn on a device is not known; worth measuring there.

## Autosave

`Autosaves.requestAutoSave` clones, then serializes on a background thread. `SaveFileWriter` writes a
temporary file and renames it over the old one. The turn button waits until it is done.
