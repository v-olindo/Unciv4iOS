package com.unciv.ui.screens.worldscreen.lens

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.unciv.logic.lens.LensOverlay
import com.unciv.logic.lens.MapLens
import com.unciv.logic.map.TileMap
import com.unciv.logic.map.tile.Tile
import com.unciv.models.tilesets.TileSetCache
import com.unciv.ui.components.tilegroups.TileGroupMap
import com.unciv.ui.components.tilegroups.TileSetStrings
import com.unciv.ui.components.tilegroups.WorldTileGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.view.CivView
import com.unciv.view.TileView
import kotlin.math.abs

/**
 *  Draws a [LensOverlay]'s tints, the on-demand hex grid and the movement range border for the 2D map, as one layer of the [TileGroupMap].
 *
 *  This is a single actor drawing only what's in view, so switching lenses doesn't create or remove actors on every tile.
 */
class LensMapLayer(
    private val tileGroups: List<WorldTileGroup>,
    private val tileMap: TileMap,
    tileSetStrings: TileSetStrings
) : Group() {
    companion object {
        private val gridColor = Color(1f, 1f, 1f, 0.3f)
        private const val gridLineWidth = 1.1f
        private val rangeBorderColor = Color(1f, 1f, 1f, 0.95f)
        private const val rangeBorderWidth = 2.6f
        /** Below this zoom the grid would only be noise, and cost thousands of quads */
        private const val minGridZoom = 0.45f
        /** Distance from tile center to a corner */
        private const val hexRadius = TileGroupMap.groupSize * 0.8f
        /** Distance from the center to an edge, for a radius of 1: sqrt(3)/2 */
        private const val apothem = 0.8660254f
        private const val outlineWidth = 2.6f
        private const val outlineInset = 3.2f
        private const val hatchAngle = 60f
        private const val hatchWidth = 2f
        private const val hatchAlpha = 0.75f
        private val hatchPositions = floatArrayOf(-0.75f, -0.25f, 0.25f, 0.75f)
        /** Clock positions of a hexagon's edges, in order of [edgeAngles] */
        private val edgeClockPositions = intArrayOf(2, 12, 10, 8, 6, 4)
        private val edgeAngles = floatArrayOf(30f, 90f, 150f, 210f, 270f, 330f)
        /** Half of the edges: the other half is drawn by the neighbors */
        private const val sharedEdges = 0b111
    }

    private val tiles: List<Tile> = tileGroups.map { tileMap[it.tileView.position()] }
    private val hexagon: TextureRegion = ImageGetter.getDrawable(tileSetStrings.hexagon).region
    private val line: TextureRegion = ImageGetter.getWhiteDotDrawable().region

    /** Parallel to [tileGroups] */
    private val fills = arrayOfNulls<Color>(tileGroups.size)
    private val outlines = arrayOfNulls<Color>(tileGroups.size)
    private val hatched = BooleanArray(tileGroups.size)
    /** Parallel to [tileGroups]: bit mask of the edges towards tiles with another outline color */
    private val outlineEdges = IntArray(tileGroups.size)
    /** By [Tile.zeroBasedIndex] */
    private val outlineByTile = arrayOfNulls<Color>(tileMap.tileList.size)
    /** Parallel to [tileGroups]: bit mask of the edges to draw */
    private val gridEdges = IntArray(tileGroups.size)
    /** By [Tile.zeroBasedIndex] */
    private val inGrid = BooleanArray(tileMap.tileList.size)
    /** Parallel to [tileGroups]: bit mask of the edges that border the movement range */
    private val rangeEdges = IntArray(tileGroups.size)
    /** By [Tile.zeroBasedIndex] */
    private val inRange = BooleanArray(tileMap.tileList.size)
    private var hasFills = false
    private var hasGrid = false
    private var hasRange = false
    private var edgesAreDirty = false

    init {
        isTransform = false
        touchable = Touchable.disabled
        isVisible = false
    }

    fun update(overlay: LensOverlay, civView: CivView) {
        hasFills = false
        hasGrid = false
        hasRange = false
        edgesAreDirty = true
        inGrid.fill(false)
        inRange.fill(false)
        if (overlay.lens == MapLens.None && overlay.tiles.isEmpty()) {
            fills.fill(null)
            outlines.fill(null)
            outlineByTile.fill(null)
            hatched.fill(false)
            isVisible = false
            return
        }
        for ((index, tileGroup) in tileGroups.withIndex()) {
            val tile = tiles[index]
            val lensTile = overlay[tile]
            val fill = lensTile?.fill
            fills[index] = fill
            outlines[index] = lensTile?.outline
            outlineByTile[tile.zeroBasedIndex] = lensTile?.outline
            hatched[index] = lensTile?.isHatched == true
            if (fill != null) hasFills = true
            if (overlay.showsGridAt(tile.position) && civView.hasExplored(tileGroup.tileView)) addToGrid(tile)
        }
        isVisible = hasFills || hasGrid
    }

    /** Additionally show the grid on a tile, until the next [update] */
    fun addToGrid(tileView: TileView) = addToGrid(tileMap[tileView.position()])

    private fun addToGrid(tile: Tile) {
        inGrid[tile.zeroBasedIndex] = true
        hasGrid = true
        edgesAreDirty = true
        isVisible = true
    }

    /** For the 3D map, which draws these its own way. [index] is a [Tile.zeroBasedIndex]. */
    internal fun isInGrid(index: Int) = inGrid[index]
    internal fun isInRange(index: Int) = inRange[index]

    /** Whether filling tiles to show something else would make this lens unreadable */
    fun usesFills() = hasFills

    /** Draw a border around all tiles added this way, until the next [update] */
    fun addToRange(tileView: TileView) {
        inRange[tileMap[tileView.position()].zeroBasedIndex] = true
        hasRange = true
        edgesAreDirty = true
        isVisible = true
    }

    private fun updateEdges() {
        edgesAreDirty = false
        for ((index, tile) in tiles.withIndex()) {
            gridEdges[index] = if (inGrid[tile.zeroBasedIndex]) sharedEdges or getOuterEdges(tile) { inGrid[it.zeroBasedIndex] } else 0
            rangeEdges[index] = if (inRange[tile.zeroBasedIndex]) getOuterEdges(tile) { inRange[it.zeroBasedIndex] } else 0
            val outline = outlines[index]
            outlineEdges[index] = if (outline != null) getOuterEdges(tile) { outlineByTile[it.zeroBasedIndex] == outline } else 0
        }
    }

    /** @return bit mask of the edges of [tile] whose other side is not [in the area][isInArea] */
    private inline fun getOuterEdges(tile: Tile, isInArea: (Tile) -> Boolean): Int {
        var edges = 0
        for (edge in edgeClockPositions.indices) {
            val neighbor = tileMap.getClockPositionNeighborTile(tile, edgeClockPositions[edge])
            if (neighbor == null || !isInArea(neighbor)) edges = edges or (1 shl edge)
        }
        return edges
    }

    override fun act(delta: Float) {}

    override fun draw(batch: Batch, parentAlpha: Float) {
        if (hasFills) drawFills(batch, parentAlpha)
        if (edgesAreDirty) updateEdges()
        if (hasFills) drawHatching(batch, parentAlpha)
        if (hasGrid && (parent?.parent?.scaleX ?: 1f) >= minGridZoom)
            drawEdges(batch, parentAlpha, gridEdges, gridColor, gridLineWidth)
        if (hasFills) drawEdges(batch, parentAlpha, outlineEdges, null, outlineWidth, outlineInset)
        if (hasRange) drawEdges(batch, parentAlpha, rangeEdges, rangeBorderColor, rangeBorderWidth)
    }

    private fun isInView(tileGroup: WorldTileGroup): Boolean {
        val area = cullingArea ?: return true
        // The hexagon is a bit larger than its group on all sides
        return tileGroup.x + 2 * hexRadius >= area.x && tileGroup.x - hexRadius <= area.x + area.width
            && tileGroup.y + 2 * hexRadius >= area.y && tileGroup.y - hexRadius <= area.y + area.height
    }

    private fun drawFills(batch: Batch, parentAlpha: Float) {
        val scale = TileSetCache.getCurrent().config.tileScale
        for ((index, tileGroup) in tileGroups.withIndex()) {
            val fill = fills[index] ?: continue
            if (!isInView(tileGroup)) continue
            batch.setColor(fill.r, fill.g, fill.b, fill.a * parentAlpha)
            val width = tileGroup.hexagonImageWidth
            batch.draw(
                hexagon,
                tileGroup.x + tileGroup.hexagonImagePosition.first,
                tileGroup.y + tileGroup.hexagonImagePosition.second,
                tileGroup.hexagonImageOriginX, tileGroup.hexagonImageOriginY,
                width, width * hexagon.regionHeight / hexagon.regionWidth,
                scale, scale, 0f
            )
        }
    }

    private fun WorldTileGroup.centerX() = x + hexagonImagePosition.first + hexagonImageOriginX
    private fun WorldTileGroup.centerY() = y + hexagonImagePosition.second + hexagonImageOriginY

    /** Lines parallel to one of the edges, so they continue across tiles */
    private fun drawHatching(batch: Batch, parentAlpha: Float) {
        val normalX = MathUtils.cosDeg(hatchAngle + 90f)
        val normalY = MathUtils.sinDeg(hatchAngle + 90f)
        for ((index, tileGroup) in tileGroups.withIndex()) {
            if (!hatched[index] || !isInView(tileGroup)) continue
            val color = outlines[index] ?: continue
            batch.setColor(color.r, color.g, color.b, color.a * hatchAlpha * parentAlpha)
            for (position in hatchPositions) {
                val offset = position * hexRadius * apothem
                // Width of a hexagon at that distance from its center
                val length = 2 * hexRadius - abs(offset) / apothem
                batch.draw(
                    line,
                    tileGroup.centerX() + offset * normalX - length / 2,
                    tileGroup.centerY() + offset * normalY - hatchWidth / 2,
                    length / 2, hatchWidth / 2, length, hatchWidth, 1f, 1f, hatchAngle
                )
            }
        }
    }

    private fun drawEdges(batch: Batch, parentAlpha: Float, edgesByTile: IntArray, fixedColor: Color?, lineWidth: Float, inset: Float = 0f) {
        val radius = hexRadius - inset
        val edgeDistance = radius * apothem
        for ((index, tileGroup) in tileGroups.withIndex()) {
            val edges = edgesByTile[index]
            if (edges == 0 || !isInView(tileGroup)) continue
            val color = fixedColor ?: outlines[index] ?: continue
            batch.setColor(color.r, color.g, color.b, color.a * parentAlpha)
            val centerX = tileGroup.centerX()
            val centerY = tileGroup.centerY()
            for (edge in edgeAngles.indices) {
                if (edges and (1 shl edge) == 0) continue
                val angle = edgeAngles[edge]
                // A side of a regular hexagon is as long as its radius
                batch.draw(
                    line,
                    centerX + edgeDistance * MathUtils.cosDeg(angle) - radius / 2,
                    centerY + edgeDistance * MathUtils.sinDeg(angle) - lineWidth / 2,
                    radius / 2, lineWidth / 2,
                    radius, lineWidth,
                    1f, 1f, angle + 90f
                )
            }
        }
    }
}
