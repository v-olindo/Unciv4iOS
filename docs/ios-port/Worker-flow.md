# Worker flow: choosing an improvement, and not losing it to a stray tap

The owner, playing on an iPhone 16 Pro:

1. *"The worker build screen is incredibly confusing, the time left in the build is very small (2 and a sand dial) and overall
   this whole screen needs improvements."*
2. *"It's very easy to physically accidentally move the worker off the tile they're improving."*

Pictures are in `screenshots/worker-flow/`, all from `scripts/ui-sim.sh` at the iPhone 16 Pro size. Nothing here has run on a
phone or in the iOS simulator.

## Findings

### The picker
The old page (`before-*.jpg`) hides the map, shows what cannot be built at the same size as what can, glues the turns to the
name as a digit and an hourglass, shows only the difference in yields, and says "Current construction" where it means
"being built, so long to go". Starting something takes select + confirm in a far corner, or a small "Pick now!".

### When a tap moves a unit
Measured in the sim with default settings, unless said otherwise.

| Situation | Result |
|---|---|
| Tap another tile, **Move units with a single tap** off (the default) | No move. A round button appears on the tile *above* the destination |
| Tap that button | Moves at once, with no word about what ends |
| Same, setting on, destination one turn away | Moves at once (seen with an idle Warrior) |
| Finger travels up to 24 px (12 pt) | Counts as a tap |
| Finger travels 30 px (15 pt) or more | Pans the map, no offer |
| Tap that catches a flinging map (iOS only, fling is off on desktop) | By reading the code: counted as a tap. Not measurable here |

So with default settings a single tap on open map never moved a unit. The button, however, lies over a neighbouring tile:
a tap meant for that tile moves the worker. I do not know which of the two the owner met; if **Options > Gameplay >
Move units with a single tap** is on on their phone, it was the third row. An upstream report
([Unciv #8077](https://github.com/yairm210/Unciv/issues/8077)) was exactly that.

**Moving does not cancel the work.** The progress stays on the tile (`Tile.improvementQueue`) and goes on when a worker
returns; only ordering something else, or stopping, loses it. What the stray move costs is the worker's time. The warnings
therefore say "pauses", not "cancels" (`BusyWorkTest.movingAwayKeepsTheWorkDone`).

## Design

### Improvement sheet (`worldscreen/worker/ImprovementSheet.kt`)
A sheet on the right (below, upright) over the live map, which is moved so that the tile sits in the free part and is moved
back on closing.

- **Header:** the tile in words ("Grassland, Forest, River"), what it yields now, the resource, whose it is, the city.
- **Work underway:** a card of its own with "Building: Farm", the turns left large, a progress bar, **Keep building**,
  **Change** (only then are other choices shown) and **Stop building (work done is lost)**.
- **What can be started now:** large cards with the icon, name, turns as a large figure over the word, each changed yield
  as before → after with its icon, what it connects or loses, what is removed first, what it replaces. **One tap starts it**,
  and a message with **Undo** follows for six seconds (the game's own one-step undo).
- **Recommended:** the improvement that gets at the resource, else what worker automation would pick; with the reason. None
  where there is no clear one, and never in place of work underway.
- **Clear the land** and **Roads** have headings of their own. Repair has its own card.
- **Locked:** folded into "Needs research (5)" (or "Not possible yet"), compact rows with the reason; a tap opens the tech.

Removals and repairs go by their own name ("Remove Forest · 3 turns"), not "Building Remove Forest".

### Moving a busy unit (`logic/map/mapunit/BusyWork.kt`, `worldmap/BusyMove.kt`)
Busy means a move would end something: work on an improvement, set up, healing, fortified or guarding, asleep, automated,
exploring. A unit already on its way is not busy. Idle units behave as before.

For a busy unit, a tap on a destination shows the path and a labelled button: **Move here** / "Farm pauses · 5 turns left"
(with the turns to get there if more than one).

- A tap on that button, or a second tap on the destination, moves.
- A tap on other ground dismisses the offer and does nothing else.
- Nothing is accepted in the first 0.35 s, so a double tap does not move.
- The single-tap and right-click shortcuts go through the same question (`single-tap-setting-on.jpg`; right click not tried).
- Where the tap selected another unit standing on the destination, only the button moves (a second tap keeps its meaning).
- A tap that catches a moving map only stops it.

After such a move a message says what ended. It offers **Undo** if the move showed nothing new: no newly explored tile, no
unit not seen before, no ancient ruins on the way. Otherwise it says "No undo: the move uncovered something new", **and the
game's undo button is cleared too**, so that the message is true. Upstream allows undo there; see the open points.

### Showing that a unit is busy
- **Selection card:** one status line, "Building Farm · 5 turns". This and `showWorkTurns = false` on its portrait are the
  only changes in `SelectionCard.kt`.
- **Flag on the map (2D and 3D):** the icon of what is being built, larger than before, in a ring that fills, with the turns
  left beside it (`busy-worker.jpg`). In `UnitIconGroup`, which both maps use. Upstream dims the icon of any unit that is
  not idle; work in progress is now left at full strength (`TileLayerUnitFlag`). No 3D rendering code was changed.
- **Tile:** the 3D map already draws unfinished work (`TileDecorator.projectOn`) and working figures; nothing added.

## Old → new

Tried in the sim unless marked.

| Old picker | Sheet | Tried |
|---|---|---|
| "Tile owned by X", city button | Header; city button opens the city on this tile | yes |
| Tap the owner: Civilopedia | Tap the "Your tile" words | not tried |
| List of improvements, icon and name | Cards | yes |
| "N ⏳" | Large figure and "turns" | yes |
| Yield differences, maintenance | Before → after | yes (Road: 3 → 2 Gold) |
| "Provides X", resource icon | "Recommended: connects X" or "Provides X"; resource in the header opens the Civilopedia | yes / not tried |
| Crossed resource icon | "Loses X" | not tried |
| "Replaces X" | "Replaces X" | not tried |
| "Not in city work range" | Same, on the card | not tried |
| "Current construction" | Progress card | yes |
| "Remove Forest first" + "Pick now!" | "First: Remove Forest", one tap queues both | yes |
| Select, then "Pick improvement" / double tap / "Pick now!" | One tap, with Undo | yes |
| Description on selecting, tap it for Civilopedia | "?" on the card (or right click) | "?" yes |
| `KeyboardBinding.Civilopedia` on the description | **Dropped:** there is no selected entry any more | |
| Tech link on locked rows | The whole row | yes |
| "Cancel improvement order" | "Stop building (work done is lost)" | yes |
| Improvement shortcut keys, Escape | Same | yes (F, Escape) |
| Reserved for a wonder's improvement: all disabled | A line says so, nothing can be started | not tried |
| Eras-ahead limit, missing resources, borders | Same rules | unit tests for tech only |
| Repair (an action of its own, not on the page) | Unchanged under "More"; also a card on the sheet when the sheet is reachable | "More" yes; card not tried |
| Great people's "Create ...", road connecting | Untouched, separate actions | not tried |
| Survives rotating the device | **No: rotating closes the sheet** | yes (window resize) |

Also checked: portrait (`portrait-forest.jpg`), German at 150 % font (`german150-*.jpg`), French (`french-forest.jpg`),
eight added improvements with long names (`mods-*.jpg`, the ruleset was edited for the picture and restored). For German
and French the new strings were translated only for the pictures. Safe areas are the sim's emulation.

GIFs: `pick.gif`, `stray-tap.gif`, `confirm.gif`, `undo.gif`.

## Settings (Options > Gameplay)

| Setting | Default | |
|---|---|---|
| Confirm before moving busy units | On for touch devices | Off: exactly the old behaviour |
| Choose improvements on the map | On for touch devices | Off: the old picker page |

On a desktop both are off, as upstream. Both checkboxes show in the sim, ticked by default; they were not clicked there, the settings were
switched in `GameSettings.json`.

## What other 4X and strategy games do

Web research only; nothing was played, and no art, layout or text was taken. Most entries come from search summaries of
reviews and forums, which is weak evidence. `pcgamer.com` and `macworld.com` did not load. GitHub issues of Unciv could not
be read with `gh` (repository scope), public pages were used.

| Game | What was found | Lesson | Here |
|---|---|---|---|
| Unciv upstream | Single-tap move is opt-in ([#750](https://github.com/yairm210/Unciv/pull/750)); panning caused moves by long tap ([#11681](https://github.com/yairm210/Unciv/pull/11681)); a player asking for undo or confirm had single-tap move on ([#8077](https://github.com/yairm210/Unciv/issues/8077)); undo could reroll ruin rewards ([#10376](https://github.com/yairm210/Unciv/pull/10376)); a disabled picker row could be accepted ([#15760](https://github.com/yairm210/Unciv/issues/15760)) | Fast moves need consent; players cannot tell what moved their unit; undo and hidden information clash | Confirm for busy units even with single tap on; no undo after something was uncovered; locked rows cannot start anything |
| Civilization VI, iPad | Asks before attacks; a review found accidental moves annoying ([Explorminate](https://explorminate.org/mobile-experience-civilization-vi/)); multi-turn orders surprise players ([Steam](https://steamcommunity.com/app/289070/discussions/0/591757960657509304)) | Confirm what is costly; show pending orders | Adopted both |
| Civilization V | No undo in the base game; a mod adds one and refuses it after combat ([CivFanatics](https://forums.civfanatics.com/resources/civ-5-undo-last-move-mod-v1.32965/)) | Undo needs a clear limit | Adopted |
| Polytopia | Players report frequent misclicks and ask for undo when no fog was uncovered ([summary](https://game-solver.com/the-battle-of-polytopia/)) | The same limit, asked for by players | Adopted |
| Old World | Undo of single actions or a whole turn is one of its named innovations ([forum](https://forums.civfanatics.com/threads/discussion-on-undo-button.691289/), [GDC talk](https://www.gamespress.com/en-US/Soren-Johnson-GDC-2022-Talk)) | Undo lets the interface be fast | Adopted for picking (one tap + Undo). Multi-level undo rejected: a change to the game, not to the screen |
| Into the Breach | Moves can be taken back until an attack commits ([guide](https://www.gamepressure.com/into-the-breach/units/zfaa76)) | One clear point of no return | "Uncovered something" is ours |
| Age of Wonders 4 | Reports of move misclicks ([Steam](https://steamcommunity.com/app/1669000/discussions/0/3828666171743065890)) | It is not only touch | |
| Humankind, Endless Legend | Nothing useful found | | |
| Apple HIG | Undo rather than alerts for common, reversible actions ([alerts](https://developer.apple.com/design/human-interface-guidelines/alerts), [undo](https://developer.apple.com/design/human-interface-guidelines/undo-and-redo)) | | Picking: no dialog, Undo. Busy moves: an inline button, not an alert |

Rejected: asking before every move (it would slow what players do most), and "select, then confirm" in the picker (what
the owner found confusing).

## For other sessions: "N ⏳" glued to names elsewhere

Found with `grep Fonts.turn`; none of these was changed.

- **City screen** (the city session's): `ProductionPanel.kt`, `CityCard.kt`, `CityHeader.kt`, `CityTileMarkers.kt`;
  `CityConstructions.kt` (queue labels), `ViewExtensions.kt`.
- **Technology:** `TechTreeModel.kt`, `TechPickerScreen.kt`, `TechPolicyDiplomacyButtons.kt`.
- **Promotions and statuses:** `PromotionPickerScreen.kt`, `UnitDetailsPopup.kt`, `UnitPresenter.kt`, status icons in
  `SelectionCard.kt` (its city line too).
- **Other:** `TileDescription.kt` (improvement in progress), `EmpireGlanceTab.kt`, the diplomacy screens,
  `EspionageOverviewScreen.kt`, `TradeOffer.kt`.

## Open points

1. Nothing ran on a phone. Fling-stopping taps and two-finger pinches could not be tried.
2. Clearing the game's undo after an uncovering move is stricter than upstream. If the owner would rather keep it, drop the
   `clearUndoCheckpoints()` line in `BusyMove.kt` and reword the message.
3. Rotating the phone closes the sheet.
4. `ImprovementChoices` repeats the private rules of the upstream picker, to keep that file untouched. Upstream changes to
   them have to be carried over.
5. The new strings are in `template.properties` and `New-strings.md`, untranslated.
6. While the "Move here" button is up it can cover the worker's own flag.
7. Undo after a move that was ordered while a city was selected restores the game but not the unit's selection.
