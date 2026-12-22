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
| Work or free a tile | Tap the tile while the Citizens tab is open (free tiles show "+"), double tap locks. Otherwise tapping opens its card with the same actions |
| Buy a tile | Tap it, then "Buy" on its card (confirmed) |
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

## The map in 3D mode

The city screen shows the flat map even if the world is 3D. What it would take to change that:

- **Reusable:** `Map3DScene` (terrain, trees, buildings) is made once per game and shared, so a second view costs little memory. Markers and
  prices are 2D labels, which `Map3DView` already knows how to place over tiles.
- **In the way:** `Map3DView` takes a `WorldMapHolder` and its `WorldTileGroup`s. It reads scroll position, zoom and size from the holder, and the game,
  lenses, popups and fights from the world screen. The city screen has its own `CityMapHolder` with `CityTileGroup`s.
- **Steps:** put what the view needs behind an interface that both holders implement; make figures, fights and lenses optional; let the label layers
  take `CityTileGroup`; draw the yellow, green and red outlines of `CityScreen.updateTileGroups` as ground decals; darken tiles that can't be worked;
  set the camera in `centerMapIn` so that a tile stays at least 44 pt, also at the far end of the tilted view; pick tiles with the 3D view's own method.
- **Risk:** the last three. A tilted view makes far tiles smaller and lets trees and buildings cover markers, and this is the one place where every
  tile is a button. A steeper camera for this screen would be needed.
- **Cheaper:** keep the world's 3D view as a still picture behind the panels, and show the flat map only while citizens or tiles are being managed.
