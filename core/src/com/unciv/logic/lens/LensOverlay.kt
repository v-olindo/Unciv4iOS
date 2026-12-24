package com.unciv.logic.lens

import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.tile.Tile
import com.unciv.models.ImmutableColor
import com.unciv.models.stats.Stats

/** Verdict of a lens that judges tiles (currently only [MapLens.Settler]) */
enum class LensBand(val label: String) {
    Good("Good city location"),
    Okay("Acceptable city location"),
    Poor("Poor city location"),
    /** The action the lens is about is not legal here, see [LensTile.reasons] */
    Blocked("Can't found a city here"),
}

/** One line explaining why a lens shows a tile the way it does.
 *  @property text Translatable
 *  @property link Civilopedia link in the `Category/Name` format, if there is a fitting entry */
data class LensReason(val text: String, val impact: Impact = Impact.Neutral, val link: String = "") {
    enum class Impact { Positive, Neutral, Negative }
}

/**
 *  What a lens has to say about one tile. Tiles a lens has nothing to say about have no [LensTile].
 *
 *  @property position Same as [Tile.position], the key into [LensOverlay.tiles]
 *  @property fill Suggested tint **including a suggested alpha**, or null to leave the terrain untinted
 *  @property outline Opaque color for a line along the border of each area of tiles with the same [band], just inside
 *      that area. Tells the bands apart where [fill] mixes with the terrain or fog of war.
 *  @property isHatched Draw diagonal lines in the [outline] color over the tile
 *  @property band Verdict, for lenses that judge
 *  @property score Raw score behind [band], only comparable within one [LensOverlay]
 *  @property isHighlighted The renderer should put a marker on this tile (recommended city site, next border tile...)
 */
class LensTile(
    val position: HexCoord,
    val fill: ImmutableColor? = null,
    val band: LensBand? = null,
    val outline: ImmutableColor? = null,
    val isHatched: Boolean = false,
    val score: Float? = null,
    val isHighlighted: Boolean = false,
    statsProvider: (() -> Stats)? = null,
    reasonsProvider: () -> List<LensReason> = { emptyList() }
) {
    /** Yields for [MapLens.Yields], evaluated on first access: a renderer only pays for the tiles it draws */
    val stats: Stats? by lazy(LazyThreadSafetyMode.NONE) { statsProvider?.invoke() }
    /** Most important first. Evaluated on first access, as normally only one tile gets inspected. */
    val reasons: List<LensReason> by lazy(LazyThreadSafetyMode.NONE, reasonsProvider)
}

/** Explains one color or marker of a lens.
 *  @property label Translatable
 *  @property color null for the entry explaining [LensTile.isHighlighted] */
data class LensLegendEntry(val label: String, val color: ImmutableColor?, val isHatched: Boolean = false,
    /** The stat whose icon stands for it, in place of a color */
    val stat: String? = null) {
    val isMarker get() = color == null && stat == null

    // The generated one would use Boolean.hashCode(boolean), which RoboVM doesn't have
    override fun hashCode() = 31 * (31 * label.hashCode() + (color?.hashCode() ?: 0)) + (stat?.hashCode() ?: 0) + if (isHatched) 1231 else 1237
}

/**
 *  A lens applied to the current game state from one civilization's point of view. Contains explored tiles only.
 *
 *  This is a snapshot: get a new one from [LensModel] after the game state changes.
 *  Use it on the thread that created it.
 */
class LensOverlay(
    val lens: MapLens,
    val tiles: Map<HexCoord, LensTile>,
    val legend: List<LensLegendEntry> = emptyList()
) {
    /** The hex grid is only drawn on demand, and any active lens is such a demand.
     *  Doesn't check whether [position] is explored. */
    fun showsGridAt(position: HexCoord) = when (lens) {
        MapLens.None -> false
        MapLens.Settler -> position in tiles // Only where it has something to say
        else -> true
    }

    operator fun get(position: HexCoord): LensTile? = tiles[position]
    operator fun get(tile: Tile): LensTile? = tiles[tile.position]

    companion object {
        val Empty = LensOverlay(MapLens.None, emptyMap())
    }
}
