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
| Bulk actions (all cities, top of queue, disable) | "More" on the card. It is the same menu as before |
| Work or free a tile | Tap its citizen marker. Double tap locks |
| Buy a tile | Tap its price chip (confirmed), or select it and use the card |
| Steer citizens | Tap a yield to favour it; all focus modes are in the Citizens tab |
| Rename, raze, annex, statistics | **...** in the corner. Raze and annex ask first |
| Sell a building | Buildings tab, tap it, "Sell" on its card, confirmed |

Rules:
- Palace is a building, not a wonder. World and national wonders have their own headings.
- Rows show the building's own yields. The card shows the *simulated* difference, including percentages and maintenance.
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
| `CityHeader`, `YieldsBar`, `StatusChips` | Name and paging, yields and focus, puppet/resistance/king day/demand |
| `CityCard` | The card for a construction or a tile |
| `CityActionsMenu` | The rare actions |
| `ProductionCatalog`, `ConstructionPreview` | Logic without UI: grouping, and the simulated effect of a building. Unit tested |
| `CityStyle` | Sizes and small building blocks |
