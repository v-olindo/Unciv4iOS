# Map lenses and tile inspection

Covers items 10, 11 and 16 of [UI-UX-audit.md](UI-UX-audit.md). Screenshots: `screenshots/lenses/`.

## Two halves

| | Where | Depends on |
|---|---|---|
| **Model**: what a lens says about each tile | `core/src/com/unciv/logic/lens/` | game logic, `Color` - no Scene2D |
| **2D presenter**: drawing, chip bar, cards | `core/src/com/unciv/ui/screens/worldscreen/lens/` | the model |

A renderer only needs this:

```kotlin
val overlay = worldScreen.lensController.overlay   // current snapshot, renewed on every WorldScreen.update()
// or, without a world screen:
val overlay = LensModel.getOverlay(MapLens.Settler, viewer = civ, settler = mapUnit)

for (lensTile in overlay.tiles.values) {           // explored tiles only
    lensTile.position       // HexCoord, same as Tile.position
    lensTile.fill           // suggested tint including alpha, null = leave the terrain alone
    lensTile.outline        // color for a line just inside the border of each area of tiles with the same outline color, or null
    lensTile.isHatched      // draw diagonal lines in the outline color ("not allowed")
    lensTile.isHighlighted  // put a marker here
    lensTile.band           // Good / Okay / Poor / Blocked, settler lens only
    lensTile.score          // raw score, comparable within one overlay
    lensTile.stats          // yields, Yields lens only, evaluated on access
    lensTile.reasons        // List<LensReason(text, impact, civilopedia link)>, evaluated on access
}
overlay.legend                                     // List<LensLegendEntry(label, color or null for the marker, isHatched)>
overlay.showsGridAt(position)                      // draw the hex grid here (check exploration yourself)
```

- An overlay is a snapshot. Don't keep it across game state changes, and use it on the thread that made it.
- `isHighlighted` means: recommended site (Settler), unclaimed luxury you lack (Resources), next border tile (Borders),
  Holy City (Religion), city without connection (Trade routes).
- Reason texts are translatable keys, use `.tr()` or `.toLabel()`.
- The movement range is not part of the model. The 2D map outlines it instead of filling it while a lens uses fills.

## Settler lens rules

- Scores are `CityLocationTileRanker`'s, the ones the AI uses, with its 3% penalty per tile of distance.
- *Okay* starts at the ruleset's `minimumCityLocationTileValue` (53 by default, the AI's own bar). *Good* needs 1.5 times that
  **and** 80% of the best score in range. On generated 4,921 tile maps, scores have a median of 69 to 82.
- *Blocked* follows `Tile.canBeSettled` plus the unit's and One City Challenge conditions; a unit test keeps them in sync.
- Cities the player hasn't discovered are not given away: such tiles look legal until the settler stands on them.
- With no settler selected, choosing the lens rates the land around all own cities and settlers.
- The setting "Show suggested city locations for units that can found cities" controls whether it turns on by itself.
  `LensSelection` holds the on/off rules.

## Colors

Fills are light and mix with the terrain and the fog of war, so the settler bands also have an opaque outline around each area.
"Not allowed" is a hatching rather than a grey tint, which looked like fog.

## Input

- One tile is marked at a time: the one the inspection card is about, or else the selected one. The tile info box hides while
  the full card is open. Cards dock to the side away from their tile (`WorldScreen.getCardDocks`), and cover the minimap only
  if they don't fit elsewhere.
- The lens menu stays open while switching lenses, until a tap on the map or "Close".
- Tap: selects or moves, as before. With a lens on, it also explains the tile in a compact card.
- Long press: `WorldScreen.inspectTile(tileView)`, the entry point for any other trigger. Right-click does the same with a mouse,
  except when a unit is selected and "Move units with a right click" is on: then it moves the unit, as in upstream.
  Long press inspects on every platform, so that option is hidden on touch devices.
- City banners keep their own long press, which opens the city.
