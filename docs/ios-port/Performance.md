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

## Memory allocated by a turn

Collector pauses hit the frames after the computers' turn, so what a turn allocates matters. Measured on the
playtest's turn 281 Huge save (20 majors, 30 city-states), mean of 20 turns, each started from a saved state,
desktop JVM (G1). Not measured on a device, where the collector is a different one.

| | before | after |
|---|---|---|
| Allocated per turn | 1,817 MB | about 1,145 MB (-37%) |
| Collections in 20 turns | 412, 431 | 267, 252 |
| Time in the collector, 20 turns | 2.7 s | 1.9-2.0 s |
| `GameInfo.nextTurn` | 2.96-3.13 s | 2.74-3.51 s (no measurable change) |

Top allocating sites before (share of bytes, Flight Recorder samples):

| share | where |
|---|---|
| 16% | `GameContext`: four `by lazy` per instance, one instance per road tile in `getTransportationUpkeep` (fixed) |
| 11% | `getMovementToTilesAtPosition`: the reached tiles and their map entries (the result, kept) |
| 9% | same: a lambda per neighbour for the pass-through cache (fixed: `getOrPut` is inline) |
| 6% + 6% + 2% | same: the movement cost cache, a `HashMap<Int, Float>` (fixed: `IntFloatMap`) |
| 3% | `cannotPassThroughReason`: a `lazy` per call (fixed) |
| 3% | `UniqueMap.getMatchingUniques`: sequences |
| 3% | neighbour iterators in path search and zone of control (fixed: `Tile.neighborList`) |
| 6% | `MapUnit.hasUnique`: a coroutine per question (fixed) |

After these, the largest cheap one was the iterator over city-state bonus maps (also fixed). What is left is mostly
the path search's own result (`LinkedHashMap` entries and `ParentTileAndTotalMovement`); reducing it means
changing what the search returns, or searching less often, which was not attempted.

**Decisions unchanged:** a late Small game (seed 23, turn 180) played 20 more turns before and after gives the same
state hash after every turn. This needs `-XX:hashCode=2` (otherwise the order of hash sets, and with it some
choices, differs between two runs of the same code) and leaving out the random names of great people and the great
person a quest asks for. The Huge save cannot be compared like that: it is too slow with constant hashes.

## Autosave

`Autosaves.requestAutoSave` clones, then serializes on a background thread. `SaveFileWriter` writes a
temporary file and renames it over the old one. The turn button waits until it is done.
