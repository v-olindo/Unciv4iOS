# City screen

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
