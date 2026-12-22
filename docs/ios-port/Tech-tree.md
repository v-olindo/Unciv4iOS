# Tech tree and policy picker

Audit item 13. Phone landscape first, about 1184 x 600 stage units of safe area (1 unit is about 0.62 pt, 44 pt = 72 units).
Look: `Design-system.md`.

## Before

- Choosing a tech is two taps, and what it does sits in a three-line strip that covers a quarter of the height.
- About 3 of 18 columns are visible, there is no zoom, no search, no way back to the current tech.
- Lines of different techs merge, so a junction does not say what leads where.
- 2,656 actors for 80 techs.

## Screen

```
landscape
+--------+-----------------------------+--------+--------+--------+----------------------+
| Close  | Search a tech or unlock     | Queue  | Zoom   | Current|  (o) Banking       ? |
+--------+-----------------------------+--------+--------+--------+  Renaissance . 12 t  |
| Medieval era      | Renaissance era        <- stays in view     |  ####------ 180/420  |
+----------------------------------------------------------------+|  Units enabled        |
|  +------------------+        +------------------+              ||   (i) name            |
|  | (o) Guilds     v |---.    | (o) Banking    1 |---           ||       what it does    |
|  | 12t (i)(i)(i)    |   `----| 12t (i)(i)(i) +2 |              ||  Requires / Leads to  |
|  +------------------+        +------------------+              |+----------------------+
|                                                                ||[Add to queue][Research]|
+----------------------------------------------------------------+-----------------------+

portrait: the same bars on top, tree below them, detail panel docked at the bottom (45% of the height)
```

**Card, 250 x 88.** Tech icon with turns below it, name, up to five unlock icons. More than five: four and a "+N" badge.
Order of icons: units, buildings, wonders, improvements, revealed resources, abilities, then what becomes obsolete.

| State | Card | Mark, so that colour is not the only sign |
|---|---|---|
| Researched | brass | tick |
| Researching | bright blue, brass rim | progress bar |
| Queued | dark blue | order number |
| Available | verdigris | turns |
| Locked | ink, quiet rim | muted text and icons |
| Selected | brass outline | |

**Lines.** Every tech has one exit, in the middle of its right side, and one trunk in the gap behind its column. Lines
into a tech arrive at separate heights, so two techs' lines never lie on top of each other. A line that has to pass a
column with a card in its way goes through the gutter between rows. Selecting a tech lights up everything still needed for it.

**Eras.** One quiet colour band per era. The header row stays; a header's text stays visible as long as its era is.
Tapping a header goes to that era.

## Interaction

| Do | Result |
|---|---|
| Tap a card | Select: detail panel and path. Nothing is changed |
| Research (primary) | The queue becomes the path to this tech; back to the map. Off for the tech being researched |
| Add to queue / Remove from queue | Changes the queue, stays here. Removing takes along what needs the tech |
| Queue mode on, tap cards | Each tap appends the path to that tech |
| Long press, right click | Append without queue mode |
| Double tap | Same as Research |
| Pinch, Zoom button | Overview below 70%: cards show icon and name in large type |
| Current | Centre on current research, else the first available tech |
| Search | Techs and everything they unlock, in the player's language or English. A tap goes to the tech. Asking for a unit your civilization replaces finds the replacement |

A free tech (Great Scientist, Oxford University) shows a paper banner, and the primary button becomes "Take free tech". Queueing is off meanwhile.
Every change is saved at once, there is nothing to confirm on leaving.

## Code

| File in `ui/screens/pickerscreens/techtree/` | Does |
|---|---|
| `TechTreeLayout` | Card positions, eras, line routing. No libGDX, unit-tested |
| `TechQueue` | Append, replace, remove on a list of names. Unit-tested |
| `TechUnlocks` | What each tech unlocks: one list for card icons, panel and search |
| `TechSearch` | Ranking of matches. Unit-tested |
| `TechTreeCanvas` | One actor that draws bands, lines and visible cards, layer by layer |
| `TechTreeView` | Scrolling, pinch, taps |
| `TechEraHeader`, `TechDetailPanel`, `TechTreeScreen` | The rest |

Cards are not actors: 80 cards with their icons would be about 2,500. The canvas creates a card's drawables when it first
comes into view, and draws all backgrounds, then all icons, then all text, which keeps texture changes few.

**Mods.** Eras, row and column counts come from the ruleset. Two techs on the same spot: the second moves to the next free
row. A missing prerequisite is ignored. Missing icons use the usual fallback circle.

**Measured** (sim, Gods & Kings, 80 techs, same states):

| | Before | After |
|---|---|---|
| Actors on the screen | 2,656 | 111 (77 with a short detail list) |
| Draw calls | 7 to 10 | 7, also in the overview |
| Opening | 64 to 117 ms | 59 to 111 ms |

A made-up mod with 309 techs in 33 columns and up to 16 rows opened in 97 to 196 ms, with 7 draw calls.
Frame rates on a phone are not measured: there is no device here.

**Nothing moves under the finger.** The toolbar runs across the whole width, the panel lies on top of the tree instead of taking space from it,
and the banner always has its row (it names the current research when there is nothing to say). A tap scrolls the tree only if the panel opens
over the tapped card. In queue mode a tap doesn't open the panel. Space after the tree lets everything be scrolled out from under the panel.

**Turns** on a queued tech count everything before it in the queue; on others they are for that tech alone. See `screenshots/tech-tree/queue-turns.png`.

**Narrow landscape** (iPad 4:3 at UI scale "Small"): the panel takes 42%.

**Old screens.** `TechPickerScreen` and `PolicyPickerScreen` are unchanged, for clean upstream merges.
Options > Display > "Classic tech and policy screens" brings them back.

**Screenshots** in `screenshots/tech-tree/`: `start`, `mid`, `late` before and after; `overview`, `search`, `free`, `portrait`.

## Policies

```
+--------+-------------------------------------------+-------------------------+
| Close  | Culture 320/410, 4 turns                  | (o) Aristocracy       ? |
+--------+-------------------------------------------+  Tradition . adoptable  |
| +-- (o) TRADITION  3/5 --+ +-- (o) LIBERTY ----+   |  . +15% production ...  |
| |  [o]----[o]     [o]    | |      Adopt        |   |                         |
| |   |      |             | |  [o]  [o]   [o]   |   |  Finishing Tradition    |
| |  [o]    [o]            | |                   |   |  . Free Aqueduct ...    |
| |  * all five: bonus     | |  * all five: ...  |   |                         |
| +------------------------+ +-------------------+   |        [ Adopt ]        |
+----------------------------------------------------+-------------------------+
```

Branches are cards in a row that scrolls sideways, in as many rows as fit the height. Policies are 72-unit nodes with their name. The branch
header is the opening policy, the last line is the completion bonus; both can be selected like any policy.
Adopting always asks once, because it cannot be undone.
A policy that only lacks culture keeps its bright icon on a dark plate; the panel says how much is missing and for how
many turns. The panel is always there: at first it shows a policy that can be adopted, else the first branch.

`ui/screens/pickerscreens/policytree/`: `PolicyBranchLayout` (positions and lines, unit-tested), `PolicyTreeModel`,
`PolicyBranchCard`, `PolicyTreeScreen`. Both trees draw lines with `ui/theme/RoutedLine`.

Screenshots: `policy-before.png`, `policy-after.png`, `policy-branches.png`, `policy-portrait.png`.

## Not checked

Nothing has run on a device: frame rate, real pinching, and the on-screen keyboard over the search results are open.
New strings are in `template.properties` without translations.
