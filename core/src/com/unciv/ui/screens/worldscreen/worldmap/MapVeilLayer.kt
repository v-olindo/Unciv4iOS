package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.components.tilegroups.TileGroupMap
import com.unciv.ui.components.tilegroups.WorldTileGroup
import com.unciv.ui.theme.PaperVeil
import com.unciv.view.CivView
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/**
 *  Fog of war of the 2D map: paper over unexplored land, a sepia drawing for what is not in view.
 *  Replaces the per-tile fog of [TileLayerOverlay][com.unciv.ui.components.tilegroups.layers.TileLayerOverlay].
 *
 *  Keeps a small texture of what the player knows, blurred over tile borders, for [PaperVeil].
 */
class MapVeilLayer(private val tileGroups: List<WorldTileGroup>, private val worldWrap: Boolean) : Group(), Disposable {
    private companion object {
        /** Map units per texel. A hexagon is 80 units wide. */
        const val texelSize = 13f
        /** How far a tile's state spreads: about the distance to the next tile */
        const val reach = TileGroupMap.groupSize * 1.35f
        const val margin = TileGroupMap.groupSize * 1.5f
        const val maxTextureSize = 1024
    }

    private var pixmap: Pixmap? = null
    private var texture: Texture? = null
    private var columns = 0
    private var rows = 0
    private var originX = 0f
    private var originY = 0f
    private var worldWidth = 0f
    private var worldHeight = 0f

    /** Centers of [tileGroups] before the map moves any of them to wrap around */
    private lateinit var centersX: FloatArray
    private lateinit var centersY: FloatArray
    /** Per texel: inverse of the sum of what all tiles around could contribute */
    private lateinit var normalize: FloatArray
    private lateinit var knownSum: FloatArray
    private lateinit var seenSum: FloatArray

    /** Parallel to [tileGroups] */
    private val known = BooleanArray(tileGroups.size)
    private val seen = BooleanArray(tileGroups.size)

    init {
        isTransform = false
        touchable = Touchable.disabled
        for (tileGroup in tileGroups) tileGroup.layerOverlay.fogIsDrawnByMap = true
    }

    /** To be called once the [TileGroupMap] has positioned all tiles */
    private fun setup() {
        centersX = FloatArray(tileGroups.size) { tileGroups[it].run { x + hexagonImagePosition.first + hexagonImageOriginX } }
        centersY = FloatArray(tileGroups.size) { tileGroups[it].run { y + hexagonImagePosition.second + hexagonImageOriginY } }

        val left = centersX.min()
        val bottom = centersY.min()
        if (worldWrap) {
            originX = left
            worldWidth = width
        } else {
            originX = left - margin
            worldWidth = centersX.max() - left + 2 * margin
        }
        originY = bottom - margin
        worldHeight = centersY.max() - bottom + 2 * margin
        columns = ceil(worldWidth / texelSize).toInt().coerceIn(1, maxTextureSize)
        rows = ceil(worldHeight / texelSize).toInt().coerceIn(1, maxTextureSize)

        knownSum = FloatArray(columns * rows)
        seenSum = FloatArray(columns * rows)
        val total = FloatArray(columns * rows)
        for (i in tileGroups.indices) spread(centersX[i], centersY[i], total)
        // Near the edge of the map there are fewer tiles. Counting the missing ones as unknown makes the map fade into the paper.
        val fullSum = total.copyOf().apply { sort() }.let { it[it.size / 2] }
        normalize = FloatArray(total.size) { 1f / max(total[it], fullSum) }

        pixmap = Pixmap(columns, rows, Pixmap.Format.RGBA8888)
        texture = Texture(pixmap).apply { setFilter(Texture.TextureFilter.Linear, Texture.TextureFilter.Linear) }
    }

    private fun spread(centerX: Float, centerY: Float, target: FloatArray) {
        val texelWidth = worldWidth / columns
        val texelHeight = worldHeight / rows
        val firstRow = max(0, ((centerY - reach - originY) / texelHeight).toInt())
        val lastRow = min(rows - 1, ((centerY + reach - originY) / texelHeight).toInt())
        val firstColumn = floor((centerX - reach - originX) / texelWidth).toInt()
        val lastColumn = ((centerX + reach - originX) / texelWidth).toInt()
        for (row in firstRow..lastRow) {
            val dy = originY + (row + 0.5f) * texelHeight - centerY
            for (column in firstColumn..lastColumn) {
                if (!worldWrap && (column < 0 || column >= columns)) continue
                val dx = originX + (column + 0.5f) * texelWidth - centerX
                val falloff = 1f - (dx * dx + dy * dy) / (reach * reach)
                if (falloff > 0f) target[row * columns + column.mod(columns)] += falloff * falloff
            }
        }
    }

    fun update(civView: CivView) {
        var changed = false
        if (texture == null) {
            setup()
            changed = true
        }
        for ((i, tileGroup) in tileGroups.withIndex()) {
            val isKnown = tileGroup.tileView.isForceVisible() || civView.hasExplored(tileGroup.tileView)
            val isSeen = isKnown && tileGroup.isViewable(civView)
            if (known[i] == isKnown && seen[i] == isSeen) continue
            known[i] = isKnown
            seen[i] = isSeen
            changed = true
        }
        if (changed) updateTexture()
    }

    private fun updateTexture() {
        knownSum.fill(0f)
        seenSum.fill(0f)
        for (i in tileGroups.indices) {
            if (known[i]) spread(centersX[i], centersY[i], knownSum)
            if (seen[i]) spread(centersX[i], centersY[i], seenSum)
        }
        val pixels = pixmap!!.pixels
        for (i in knownSum.indices) {
            pixels.put(i * 4, (knownSum[i] * normalize[i] * 255f).toInt().coerceAtMost(255).toByte())
            pixels.put(i * 4 + 1, (seenSum[i] * normalize[i] * 255f).toInt().coerceAtMost(255).toByte())
            pixels.put(i * 4 + 3, -1)
        }
        pixels.position(0)
        texture!!.draw(pixmap, 0, 0)
    }

    override fun act(delta: Float) {}

    override fun draw(batch: Batch, parentAlpha: Float) {
        val texture = texture ?: return
        // More than the visible area where the map ends within the screen
        val area = cullingArea ?: return
        PaperVeil.draw(batch, parentAlpha, area.x, area.y, area.width, area.height,
            texture, originX, originY, worldWidth, worldHeight, worldWrap)
    }

    override fun dispose() {
        texture?.dispose()
        pixmap?.dispose()
        texture = null
        pixmap = null
    }
}
