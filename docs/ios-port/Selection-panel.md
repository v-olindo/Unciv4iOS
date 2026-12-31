# The selection card (touch devices)

The owner, on an iPhone 16 Pro: *"This bottom left box takes up LOTS of prime real estate for not much info gain."*

The framed panel at the bottom left was 224×107 pt (230×107 upright) whatever it said, even with nothing selected.
It is replaced by one row that is as wide as its content, 46 to 48 pt tall, and absent when nothing is selected.

Desktop keeps the upstream panel. On phones and tablets the old panel is still there under
Options > Display > **Compact selection panel** (on by default).

Screenshots are in `screenshots/selection-panel/`: `land-*.jpg` and `port-*.jpg` show before and after for every state,
from `scripts/ui-sim.sh` at the iPhone 16 Pro size. Moving: `card-select-cycle.gif` (select, next arrow, swipe both
ways, close) and `card-details.gif`. Nothing here has run on a device or in the iOS simulator.

## Audit and result

Sizes in points, landscape. The old panel is 224×107 (about 24,000 pt²) in every row, plus a close button on its corner.

| State | Old panel showed | Already on screen elsewhere | New | Size (area) |
|---|---|---|---|---|
| Nothing selected, idle units | "Units", "9 idle", arrows | Turn button: "Unit needs orders, 9 units idle" | Nothing. When the turn button is about something else, the unit badge above it carries the count | 0 |
| Nothing selected, all skipped | "Units", "9 skipping" | Overview > Units | Nothing | 0 |
| Own city | Name, strength, bombard strength | Name plate: name, strength, population, construction | Name, health if damaged, strength, bombard, construction and turns. Tap enters the city | 209×46 (9,500) |
| Military unit, hurt, promoted | Name, icon, promotions, health, moves, strength, XP | Health bar on the map flag | Arrow, icon, name, promotions / health, moves, strength, XP | 237×46 (10,800) |
| Fortified | As above, no word for what it does | Flag | Adds "Fortified +40%" | 249×46 (11,300) |
| Civilian | Name, moves | | Same, in less room | 151×46 (6,900) |
| Great person | Name with type, moves | | Name, then type | 230×46 (10,500) |
| Embarked | Name, moves, strength, XP | Flag shape | Adds "Embarked" | 245×46 (11,200) |
| Air | Moves, strength, ranged, range, interception, XP | | The same, interception range is in the details | 262×46 (11,900) |
| Missile | Moves, strengths, range, XP | | The same | 236×48 (11,400) |
| Very long name | Shrunk to unreadably small | | Cut off with "...", the full name is in the details | 260×46 (11,800) |
| Spy | Name, rank | | The same | 130×46 (5,900) |
| Foreign unit or city | The "Units" summary, beside the tile's own card | Tile box, inspection card, city popup | Nothing | 0 |

Foreign units and cities cannot be selected (spectators aside), so the panel never had anything to say about them.

## The card

```
+-----------------------------------------------+
| ▶   (icon)   Warrior  (^)(o)              ✕ |
| 8            56%  →2/2  ⛨8  XP 25/10          |
+-----------------------------------------------+
```

| Part | Tap | Hold | Also |
|---|---|---|---|
| Arrow with the number of other idle units. Only there if there is one | Next idle unit | Previous | Swipe left or right on the card |
| Icon and text | Unit: details. City: enter it. Spy: show on map | Rename | |
| Cross | Deselect | | |

- **Details** (`details-popup.jpg`): health, movement, strengths, range, interception, religious strength, XP, status,
  promotions by name; **Show on map**, **Rename**, **Civilopedia**, **Promotions**.
- Words (status, type of a named unit) and promotion icons go beside the name where there is room, else after the numbers.
- A third line, from a large font or a long translation, makes the card taller. Nothing sticks out of the frame.
- The arrow and cross are 34 pt wide to look at; their touch areas reach outward to 45 pt.
- It fades in over 0.16 s (`Appear`) when what is selected changes, not when numbers do.
- It is rebuilt only when something on it changes; nothing runs per frame.

### Why not exactly the suggested chip

- **One arrow, not two.** Two 44 pt arrows cost 90 pt of width. Previous is a hold or a swipe right. The arrow is at the
  left end, which never moves, so tapping it again cannot hit something else.
- **Details in a popup, not an expanding card.** Growing the card would push the action bar up while it is being used,
  and needs a new layout case for the battle and tile cards.
- **A city chip is kept** instead of folding numbers into the plate: the plate belongs to the map renderers, and the
  chip is where bombard strength, rename and "deselect" live.

### What changed around it

- The action bar sits on the card, so in landscape it is about 60 pt lower than before.
- Upright, the turn button is taller than the card and the bar reaches over it, so the bar stays above the turn button.
- The battle preview, tile card, minimap, lens button and notifications place themselves as before
  (`stress-battle.jpg`).

### Differences from before

- A tap on the icon no longer opens the Civilopedia directly, and a tap on the stats no longer centres the map: both are
  buttons in the details.
- The "N skipping" count has no place any more. Overview > Units lists them.
- With a keyboard (iPad), `,` and `.` cycle units only while something is selected.
- The `land-*.jpg` and `port-*.jpg` pictures of the card predate the slim chrome below.

## The other fixed chrome

The owner looked at a mockup (`mockup-slim-chrome.jpg`) of proposals A, B and C and chose them. They are built, on
touch devices only, each with a switch under Options > Display that is on by default. Desktop is unchanged.

| | Switch | Was | Now |
|---|---|---|---|
| A | **Icon-only shortcut buttons** | Technologies, Policies, Diplomacy, Espionage, Undo, Tutorial: 64×51 with names | 45×45 icons |
| B | **Small turn button** | 154×64 | 126×53 |
| C | **Minimap opens from a button** (phones) | Always on the map | A "Map" chip beside "Lenses" |

Sizes are points. Before and after: `chrome-A-*`, `chrome-B-*`, `chrome-C-*` and `chrome-all-*`, landscape and upright.

### A. Shortcut buttons
- **Research** (`research-button.jpg`): the tech's own icon, a ring for how far along it is, the turns left in the corner.
  With nothing chosen the button is gold, like the turn button, with a "!".
- Holding a button shows its name, and for research the tech and turns. A tap does what it did.

### B. Turn button
- The text shrinks from 20 until every word is whole and everything fits (`turn-states-en.jpg`, and German and French
  at the largest font, `-de150`, `-fr150`). A very long text takes the icon's place too.
- The icon and text now keep the padding the frame art asks for.
- **Waiting and working** are the dark turn button with the brass frame, in cream text. The game disables the button
  then, and used to show the flat dark box of any disabled button.

### C. Minimap
- The chip opens the map above the turn button, larger than before (`minimap-open-close.gif`,
  `minimap-open-port.jpg`). Tapping and dragging in it move the view and it stays open. A tap beside it closes it,
  and that tap does nothing else. While closed it is not drawn.
- **Show minimap** keeps its meaning: off, there is no map and no chip. To have the map always on, turn the new switch
  off.

### Margins that changed with this
- Action bar: the icons sat on the frame where the label had two lines. Smaller icons, more padding, labels shrink
  rather than cut off, and at the large font sizes the slots are wider. Upright, "Skip all" stands above the bar.
- Lens chips are 80 units high, as the turn button, with their icons inside the frame (`lenses-open-land.jpg`).
- The tutorial tile is an icon like its neighbours (`tutorial-tile.jpg`).

One thing still cuts off: at the largest font in German, "Luftraumsäuberung" (Air Sweep) ends in "..." on the action bar
(`font150-land.jpg`).

## Still only proposals

| | Element | Proposal | Cost or risk |
|---|---|---|---|
| D | Lenses button | An icon chip in the top-left row | Moves a control the hand knows |
| E | Tutorial banner | Show as a toast once, keep the tasks in the menu | New players may miss the tasks |
| F | Top bar (874×48) | Float the yields as pills over the map, no bar | A bigger change: notch and Dynamic Island, contrast over bright terrain |
