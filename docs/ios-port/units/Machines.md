# Machines: siege engines, guns, vehicles and aircraft

The record of the session for machines and their crews. Modelled in Blender with [tools/models3d/studio](../../../tools/models3d/studio/README.md) (`works.py` and what it uses); one reference sheet for each in [refs](refs). The state of all
units is in [Unit-models.md](../Unit-models.md), how they move in [Unit-locomotion.md](../Unit-locomotion.md).

## Stage 1: Catapult, Trebuchet, Cannon, Artillery, Tank

| Unit | What it is | Nations |
|---|---|---|
| Catapult | Roman onager with a sling, after the one at Hjemsted and Payne-Gallwey's drawing; three ballistarii | one for all |
| Trebuchet | The counterweight engine of Warwick and Nykøbing, a good half as large: treadwheels, hinged box, trough; an engineer and two men. It travels as a wagon load and is put up where it halts | one for all |
| Cannon | Gribeauval's 12-pounder, brass on an olive-green carriage; sponge, rammer, linstock, bucket, drag ropes | France (gunners in blue), England (block trail, lead grey, Royal Artillery); all others the generic one |
| Artillery | Krupp's 7.5 cm of 1903, which a dozen armies bought | France 75 mm M1897, America the same as used in 1918, Germany 7.7 cm FK 96 n.A. in three colours, England 18-pounder, Russia 76 mm M1902 |
| Tank | M4A3 without markings | Russia T-34-85, America M4A3, England Cromwell IV. Panzer (Germany's own unit): Panzer IV H |

Still from the older generator: Tank for Austria, China, France, Japan and the Steppe, and everything else of this session's list (stages 2 and on). The gun of Asia and of the Near East is gone: it was the Krupp as well.

### Beside the photographs

For each: a photograph, the high mesh from the same side, and the mesh with its pictures as the game gets it.
@@BESIDE@@

### In the game, at true pixels of an iPhone 16 Pro

Left the old model, right the new one, zoom 7. No lens.
@@FILMS@@

All of them [at today's closest zoom](../screenshots/units/machines/all-3.5.gif) (3.5) and [at the default one](../screenshots/units/machines/all-default.gif), above as it was, below as it is.

### Every action from three sides, and every hand

@@SHEETS@@

The wires of the near and the far mesh: @@WIRES@@

### Tests

`mtest.py`, over all clips but falling and resting, every third moment of a clip for cuts, every moment for grips. Measures are centimetres of the real thing.

@@TABLE@@

How to read it. *Grips*: moments at which a hand is on something, and the farthest it ever is from it, most often for a tenth of a second while it takes hold or lets go. *Cuts through*: pairs of a part of the machine and a part of somebody, or of
two people, that cross in any clip. *Contacts meant* are those of `TOUCH` in the unit's file. *Shot leaves*: how far the mouth of the barrel is, at the moment of the shot, from where the game lets the shell go; stones are handed over where the sling has them.

### What it costs

@@COST@@

### What changed in the game

- `UnitModel.muzzle`, `UnitModel.loosed`: shells start at the mouth of the barrel and stones where the sling lets go of them, whatever the model is. The fight waits for a model's own strike (1.8 s for the trebuchet) instead of a fixed 0.9 s.
- Clips `reload`, `settle` and `rest` (played before too, if a model had them) are there for all five.
- A crash is fixed that turned the 3D map off for the rest of the game: a unit that set out in the very frame it came into sight, with no formation yet, divided by zero in `addPuff`. It was there before this work.

### Strong and weak

@@WEAK@@
