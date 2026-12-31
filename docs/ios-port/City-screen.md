# City screen

> **Being replaced on phones.** The owner on the iPhone 16 Pro: *"This screen is incredibly messy and hard to navigate. The side
> windows [...] take up massive amounts of real estate and it's hard to see the main city screen and what to do."* And: *"it's not
> very clear that the monument is in build."* Stage 1, mockups, is below. Until stage 2 is built, the game still shows the screen
> described from "The panels" on.

# The phone screen, stage 1: jobs, principles, mockups

Pictures: `screenshots/city-screen-phone/mockups/`. They are the real game in the sim at iPhone 16 Pro size with real saves, not drawings;
the buttons in them do nothing yet.

## What the screen is for

How often is a judgement from the rules and from the saves of the playtests. Nobody has counted taps.

| Rank | Job | How often | Needs |
|---|---|---|---|
| 1 | **See what is being built, choose what comes next**, or buy it | Nearly every visit; the game itself opens the screen for it | Name, progress, turns, queue, choices with effect and price |
| 2 | **See how the city is doing** and go to the next one | Every visit, at a glance | Name, citizens and growth, yields, borders, defence |
| 3 | **Citizens and tiles**: move or lock a citizen, set a focus, buy a tile | Every few visits | The land from above, who works where, prices |
| 4 | Look up a building, specialists, great people, religion | Now and then | Lists |
| 5 | Sell, rename, annex, raze, statistics, bulk production, disable | Rarely | A menu |

Jobs 1 and 2 are the reason for about every visit, and 3 for most of the rest. The old screen gives all five the same weight, all the time.

## Principles

| Principle | From |
|---|---|
| The world fills the screen, menus stay legible *"without obscuring other content"* | Apple, [Designing for games](https://developer.apple.com/design/human-interface-guidelines/designing-for-games) |
| Targets of 44 pt by default, text not below 11 pt, safe areas respected | the same |
| A sheet is for one task that belongs to what is behind it; only one at a time; it is as high as it needs to be | Apple, [Sheets](https://developer.apple.com/design/human-interface-guidelines/sheets) |
| Decide what is always visible and what goes into a menu; do not show too much at once | Midjiwan on Polytopia ([interview](https://mobidictum.com/christian-lovstedt-midjiwan-polytopia-minimalism/)) |
| More of the game, less interface; elaborate controls went unused | Hypemasters on a mobile RTS ([article](https://medium.com/hypemasters/mobile-rts-interface-the-story-of-how-hypemasters-rediscovered-the-genre-dc7fbaa5b05c)) |
| Prices, workers and yields answer different questions, so each has a mode of its own | our own screenshots |
| Say it in words: "7 turns left", not a number beside an hourglass | the owner's remark |

The two Apple pages were read in full. The two articles could not be opened from here, only the summaries a search gave: treat those rows as
leads, not quotations. No screenshots of other games' city screens were studied for the same reason.

## Three layouts

![landscape](screenshots/city-screen-phone/mockups/compare-land.jpg)
![upright](screenshots/city-screen-phone/mockups/compare-port.jpg)

Share of the window that no panel covers, measured on the same city:

| State | Now, landscape | A | B | C | Now, upright | A | B | C |
|---|---|---|---|---|---|---|---|---|
| Just opened | 43 % | **85 %** | 73 % | 69 % | 40 % | **76 %** | 71 % | 59 % |
| Choosing, 2 rows | 43 % | 72 % | 73 % | 69 % | 40 % | 66 % | 71 % | 59 % |
| Choosing, late game, long queue | 43 % | 65 % | - | - | - | - | - | - |
| Tile tapped | not measured | 85 % | - | - | not measured | 80 % | - | - |
| Details open | 43 % | 75 % | - | - | 40 % | 72 % | - | - |

"Now" is flattering in landscape: part of its 43 % is land outside the panels, left and right of them, where the city never is.

- **A, drawers (chosen).** The city fills the screen. One line on top, "Now building" bottom left, three buttons bottom right. Each opens
  one thing, as large as its content, and only one at a time.
- **B, a rail.** Choices always lie along the bottom, one tap instead of two. But a cell has no room for what a building does or costs, 30 units
  and buildings mean scrolling sideways, and the rail is there also when nothing has to be chosen.
- **C, one column.** The nearest to today: one panel at the side instead of two. Everything in one place, but a third of the screen is
  taken for good, and mostly empty in the early game. That is what the complaint was about.

**Why A.** It is the only one in which the city is the subject when nothing is to be decided, and the first look falls on city, then on the
card, which says what is going on. The price is one tap more than B for choosing. If that turns out to annoy, B's rail can replace A's drawer without touching
the rest.

## A in detail

![states](screenshots/city-screen-phone/mockups/a-states-land.jpg)
![states upright](screenshots/city-screen-phone/mockups/a-states-port.jpg)

- **Header.** Previous, name, next; citizens in a ring that fills until the next one; turns until the borders grow, likewise; defence, with a health bar if
  damaged; the yields. Upright it takes two lines. A tap opens Details.
- **Now building.** The words "Now building" ("Now training", "Now producing", "Puppet is building"), the name, a bar, "7 turns left · 0/123", and a ring around the picture whose
  pale part is what this turn will add. What comes next is numbered 2, 3, ... With nothing in production the card is **gold: "Nothing is being built"**.
- **Choosing.** What is in production stands apart at the top, framed, and is not in the list below, which is headed "Add to the queue". Queued ones keep
  their number there. A price is shown only where the gold is there. The drawer closes when the choice went into production, and stays when it went into
  the queue, so that several can be queued; a tap on the city closes it.
- **Citizens** and **Buy tile** are modes with the land from above. Only the second shows prices. One bar at the foot says what to do, and turns into the
  tile's card when one is tapped, so nothing ever lies on the land.
- **One way back.** The corner shows an arrow while something is open and a cross otherwise. "Done" in the bar and Back do the same.
- **What needs a decision is gold**: nothing in production, an idle citizen. A tile that can be paid for only shows its price on the button.

![German, font 150 %](screenshots/city-screen-phone/mockups/a-font150-german.jpg)

## Everything the old screen did, and where it goes

"Tried" is ticked in stage 2, when it has been done in the sim.

| Action or information | Old | A | Tried |
|---|---|---|---|
| Queue something | Row in the left panel | Now building > row | |
| What it does, unlocks, needs | **i** or hold | the same | |
| Buy with gold | i > card > Buy | Price on the row, or the card | |
| Buy with faith and the like | card | card | |
| Reorder, remove | Queue strip | Now building > Next > Change | |
| Add to all cities, to the top, disable, saved promotions | card > ... | the same | |
| Pick a tile for a building that needs one | Hint over the map | The bar at the foot | |
| Assign, free, lock a citizen | Citizens tab, tap or double tap | Citizens | |
| Focus, avoid growth, reset | Yields, Citizens tab | Citizens > Focus | |
| Specialists, great people | Citizens tab | Citizens > Focus, Details > Citizens | |
| Buy a tile, buy a ring of tiles | Tap a price > card | Buy tile > tap | |
| Tile's full text, other city on the tile | card > i | bar > i | |
| Growth, borders, resistance, king day, demanded resource, city resources, units | Growth tab, chips | Header, Details > City | |
| Buildings, find on the picture, sell | Buildings tab > card | Details > Buildings > card | |
| Religion | Religion tab | Details > Religion | |
| Statistics, rename, annex, raze, stop razing | Stats, ... | Details > City | |
| Next and previous city | Arrows | Arrows, swipe on the city | |
| Leave | X, Back | the same | |
| Spying on a foreign city | No production panel | No card, no modes | |
| Keyboard shortcuts | on the widgets | the same | |

## Found in the mockups, to be solved while building

- At 150 % the price on a row is cut off (1,000 reads "1.0").
- "Buy tile" must go or say why when there is nothing left to buy.
- The new texts are English only.
- Status such as resistance or a demanded resource is not in the mockups yet.
- In the modes, yields are small below the markers in a city with much land.
- Suggestion for the sessions that own the 3D cities: scaffolding in the city for what is being built.
- A moving camera is not planned: the city is a still picture, and every step of a move would cost a full frame of the 3D map.

The mockups are in `cityscreen/phone/CityLayoutMockups.kt`. Nothing in the game leads there, and the file goes away in stage 2; the header, the card and
the rows next to it (`SummaryBar`, `NowBuilding`, `BuildChooser`) stay.

# The panels (the screen until stage 2)

Audit item 12. Look and tokens: `Design-system.md`. Screenshots: `screenshots/city-screen/`.

**Idea:** the city's land is the picture, two brass-framed panels stand beside it, and everything that asks for a
decision comes up as one card between them. Panels have a fixed size. Only their contents scroll or switch by tab.

## Landscape (phone: 1184 x 600 units, 1 unit = 0.62 pt)

```
+------------------+---------------------------------+----------------+
| [icon] Library   |   <    * Babylon  21     >      | ...        X   |
|  =====>  4 turns |     [puppet] [demands Salt]     | yields 4 x 2   |
| (o)(o)(o)  Queue |                                 |  tap = focus   |
|------------------|        the city's tiles         |----------------|
| Unit Bldg Wndr + |                                 | City Citz Blt R|
|------------------|     (40g)   (worked)  (next: 5) |----------------|
| [ic] Temple   i  |                                 | growth         |
|      +2  5 turns | +-----------------------------+ | borders        |
| [ic] Market   i  | | card: a build or a tile     | | status         |
| ...scrolls       | | what it does, buy, sell     | | ...scrolls     |
+------------------+-+-----------------------------+-+----------------+
```

## Portrait (600 x 1159 units)

```
+--------------------------------------+
|  <     * Babylon  21     >   ...  X  |
|  80    11    26   273   68   -8   6  |   yields, tap = focus
|       [puppet] [demands Salt]        |
|                                      |
|           the city's tiles           |
|  +--------------------------------+  |
|  | card (over the map)            |  |
|  +--------------------------------+  |
| [   Production   ] [     City     ]  |   one sheet, two faces
| current build    | queue             |
| Units  Buildings  Wonders  Other     |
| rows...                              |
+--------------------------------------+
```

## Behaviour

| Want | Do |
|---|---|
| Queue something | Tap its row. The queue strip above updates at once |
| Know what it does first | Tap **i**, or long-press the row: the card shows the change in this city's yields, upkeep, turns, what it unlocks |
| Reorder, remove | Tap the queue strip: the list below becomes the queue, each row with up, down and remove |
| Buy | On the card: "Buy" with price and currency, grey if unaffordable, always confirmed |
| Bulk actions (all cities, top of queue, disable) | **...** on the card. It is the same menu as before |
| Work or free a tile | Tap the tile while the Citizens tab is open (free tiles show "+"). Otherwise tapping opens its card with the same actions. Double tap locks, whichever tab is open |
| Buy a tile | Tap it, then "Buy" on its card (confirmed). The card stays, so the next one can be tapped right away |
| See more of the map | Landscape: arrow at the foot of either panel. Portrait: tap the open sheet tab. Remembered until the app closes |
| Steer citizens | Tap a yield to favour it; all focus modes are in the Citizens tab |
| Rename, raze, annex, statistics | **...** in the corner. Raze and annex ask first |
| Sell a building | Buildings tab, tap it, "Sell" on its card, confirmed |

Rules:
- Palace is a building, not a wonder. World and national wonders have their own headings.
- Rows and card show the *simulated* change of this city's yields, including percentages and maintenance. Not in it: effects on
  other cities, free gifts on completion, and citizens moving afterwards.
- A queued building keeps its row (with a tick), so rows don't move under a tapping finger.
- Touch targets are 72 units (44 pt) on phones, 48 on iPad and desktop.
- Colours and shapes come from the skin; other skins get plain fallbacks.

## Code

The upstream widgets are untouched and still available: Options > Display > "Classic city screen". That keeps upstream
merges simple. `CityScreen` keeps the map, selection and actions; if the classic layout is off it hands the widgets to
`cityscreen/panels/`:

| File | Job |
|---|---|
| `CityPanels` | Creates and places everything, decides orientation, tells the map which area is free |
| `ProductionPanel`, `CityInfoPanel` | The two panels |
| `CityHeader.kt` (also `CityCornerButtons`, `CityActionsPopup`, `StatusChips`), `YieldsBar` | Name and paging, yields and focus, puppet/resistance/king day/demand |
| `CityCard` | The card for a construction or a tile |
| `CityTileMarkers` | Citizens, prices and the next border tile on the map |
| `ProductionCatalog`, `ConstructionPreview`, `CityNumbers` | Logic without UI: grouping, and the simulated effect of a building. Unit tested |
| `PanelStyle` (theme package) | Sizes and small building blocks |

## Where things went

| Before | Now |
|---|---|
| Garrison icon next to the name | City > Growth > Units, with every other unit in the city including aircraft |
| Unassigned population, reset, avoid growth, focus, specialists, great people | City > Citizens |
| Resistance, king day, demanded and city-wide resources | City > Growth; the urgent ones also as chips on the map |
| Religion | City > Religion, only if there is any |
| Buy buttons above the list | On the card |
| "Exit city" | X in the corner, or Back / Esc (which first closes an open card) |

## Limits

- Markers take no taps themselves, the whole tile does: at least 84 x 72 units at the default zoom. Zooming out makes it smaller.
- Yields show only on worked tiles. Those of free tiles appear with the Citizens tab.
- Confirmation popups keep the shared popup buttons, which are about 50 units high.
- New texts are only in English until translated.

## Why not?

Everything that is disabled says why when it is tapped: `Button.disableWithReason` and `Actor.dimWithReason` in `ui/theme/DisabledReason.kt`.
The reasons for buying are in `BuyButtonFactory.getRejection`, in the order in which the game decides.

After a purchase the card keeps showing what was bought and ignores taps for 0.7 seconds, so that a second tap can't do something else.

## The city in 3D mode

If the world is shown in 3D, so is the city: a still picture of it and its land is behind the panels. "Tiles", or a tap on the picture, switches
to a second picture that looks down on the land its citizens can work, "City view" back. The tiles also come by themselves while citizens are
managed or a tile has to be picked, and stay while tiles are being bought. A tap on a wonder, the palace or a public building tells its name instead
(a tap on that opens its card), and choosing a building in the list shows its name over it. The list marks which buildings can be seen there; one that is not among them is put there when it is chosen. The pictures have no units and do not move.

- `CityLand` draws everything about the tiles on top of the second picture: citizens, yields, prices and outlines, and it
  dims what this city can't work. It is above the picture, so no model can hide a marker. The borders are part of the picture. The markers are those of the flat map (`CityTileMarkers`).
- The `CityTileGroup`s of the flat map still exist. They decide the state of each tile and take the taps `CityLand` passes on; they are just not drawn.
- One fixed view, without panning or zooming. `StillView.centerIn(area, tiles)` makes the tiles the city has, can borrow or can buy just fill
  the free area. With all 37 tiles in it they are smaller than 44 pt, so a tap goes to the nearest tile's middle, wherever it lands. Buying
  always asks first. Folding panels away makes the tiles larger.
- A tile's card is low: name, yields, who works it, and the buttons; **i** opens the full text. It lies where no tile is: in portrait on the panel
  below the map, in landscape over the city's name. There it reaches a little into the map. If the tiles need all the room, the land moves down
  while the card is open, over the strip of the "City view" button, which goes away meanwhile. A double tap counts for the tile of its first tap.
- The status chips are hidden here, they would lie on tiles. The "City view" button goes to one side if no tile is there.
- The flat map with its hexagons remains for when 3D is off or fails, and for the classic layout.
- Both pictures use the same memory, so only one can be shown. While the next is being built, the last one stays.
- "City view": the camera is low and close, about as close as the world map can be zoomed, and aimed so that the town is in the middle of what the panels leave free.
  Borders are left out: `ChunkScenery.decalIndicesWithoutBorders`.
- `StillView` (map3d package) draws it once with `Map3DScene.draw(isBare = true)`. After that every frame only copies it.
- **Memory:** none of its own. It borrows the buffer that the world screen fills anew for each of its frames; checked in the sim that it is
  allocated once, at the same size (1468 x 744 on the phone in landscape: 4.2 MB of colour, plus depth), also after paging through cities and going back.
- It is drawn again when the panels are folded away, and when the app comes back to the front.
- Land that the world screen has not shown yet is built first, about 12 ms per frame, which took 1 to 3 frames in the sim. The backdrop shows meanwhile.
- What is bought or built while the screen is open appears in it the next time the world screen was updated.
- If drawing fails, the flat map is shown.

A fully interactive 3D view here was considered and not done: far tiles would be smaller than 44 pt, and trees and buildings would cover the markers.
