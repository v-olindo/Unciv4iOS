package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import com.unciv.models.stats.Stat
import com.unciv.models.stats.Stats
import com.unciv.ui.images.ImageGetter
import com.unciv.view.CivView
import com.unciv.view.TileView
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow

/**
 *  What the tiles yield, as pictures and numbers lying over the land. The flat map has a group of actors on each tile for this, which cost as many draw
 *  calls; here all of a stretch of land is one mesh, made when it first comes into view.
 *
 *  From afar all of it would be a wall of icons. There only the tiles that the player's cities can work show something, and only what they are best at.
 */
internal class MapYields(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    enum class Style { Hidden, Small, Large }

    /** Tiles that are drawn together */
    private class Cell(val tiles: IntArray, val x: Float, val z: Float, val halfWidth: Float, val halfDepth: Float) {
        val near = BillboardBatch(isRefilled = true)
        val far = BillboardBatch(isRefilled = true)
        var isStale = true
        var isEmpty = true
    }

    private val cells: List<Cell> = (0 until grid.size)
        .groupBy { ((grid.x[it] - grid.minX) / CELL_SIZE).toInt() to ((grid.z[it] - grid.minZ) / CELL_SIZE).toInt() }.values
        .map { tiles ->
            val sorted = tiles.sortedBy { grid.z[it] }.toIntArray() // from back to front, as they may overlap
            val minX = tiles.minOf { grid.x[it] }
            val maxX = tiles.maxOf { grid.x[it] }
            val minZ = grid.z[sorted.first()]
            val maxZ = grid.z[sorted.last()]
            Cell(sorted, (minX + maxX) / 2, (minZ + maxZ) / 2, (maxX - minX) / 2 + 1.5f, (maxZ - minZ) / 2 + 1.5f)
        }
    private val sample = TerrainField.Sample()
    private var style = Style.Hidden
    private var tiles: List<TileView> = emptyList()
    private var civView: CivView? = null
    /** Within reach of the player's cities. All, if there are none yet. */
    private val isWorkable = BooleanArray(grid.size)
    private var icons = iconRegions()
    private val digits = (0..9).map { region("Digit $it") }

    private fun iconRegions() = Stat.entries.map { region("Yield ${it.name}") }
    private fun region(name: String): TextureRegion? = ImageGetter.getDrawableOrNull("MapMarkers/$name")?.region

    /** Nothing is worked out before it can be seen
     *  @param tiles By index */
    fun update(tiles: List<TileView>, civView: CivView, style: Style) {
        this.style = style
        if (style == Style.Hidden) return
        this.tiles = tiles
        this.civView = civView
        icons = iconRegions() // others after a change in the options
        for (cell in cells) cell.isStale = true
        findWorkable()
    }

    private fun findWorkable() {
        isWorkable.fill(false)
        var rim = tiles.indices.filter { tiles[it].isCityCenter() && tiles[it].owningCity()?.isOwnedByViewer() == true }
        if (rim.isEmpty()) return isWorkable.fill(true)
        for (tile in rim) isWorkable[tile] = true
        repeat(WORK_RANGE) {
            val next = ArrayList<Int>()
            for (tile in rim) for (k in 0 until 6) {
                val other = grid.neighbors[tile * 6 + k]
                if (other < 0 || isWorkable[other]) continue
                isWorkable[other] = true
                next.add(other)
            }
            rim = next
        }
    }

    private fun fill(cell: Cell) {
        cell.isStale = false
        cell.isEmpty = true
        cell.near.begin()
        cell.far.begin()
        for (index in cell.tiles) {
            val tile = tiles[index]
            if (!tile.isExplored() && !tile.isForceVisible()) continue
            val stats = tile.getTileStats(civView)
            x = grid.x[index]
            // In front of a city's houses
            z = grid.z[index] + (if (tile.isCityCenter()) 0.62f else 0f)
            y = field.surfaceHeight(index, x, z, sample)
            if (style == Style.Large) addNumbers(cell.near, stats) else addStacks(cell.near, stats)
            if (isWorkable[index]) addBest(cell.far, stats)
            cell.isEmpty = false
        }
        cell.near.finish()
        cell.far.finish()
    }

    // The tile that is being dealt with
    private var x = 0f
    private var y = 0f
    private var z = 0f

    private fun BillboardBatch.add(region: TextureRegion?, right: Float, up: Float, width: Float, height: Float, towardsEye: Float = TOWARDS_EYE) =
        region?.let { add(it, x, y, z, width, height, right, up, towardsEye, Color.WHITE) }

    /** @return its width */
    private fun BillboardBatch.addNumber(amount: Int, left: Float, up: Float, height: Float): Float {
        val width = height * DIGIT_SHAPE
        val count = digitCount(amount)
        var rest = amount
        for (i in count - 1 downTo 0) {
            add(digits[rest % 10], left + width / 2 + i * width * DIGIT_ADVANCE, up, width, height, TOWARDS_EYE + 0.01f)
            rest /= 10
        }
        return numberWidth(amount, height)
    }

    private fun digitCount(amount: Int) = if (amount < 10) 1 else if (amount < 100) 2 else 3
    private fun numberWidth(amount: Int, height: Float) = height * DIGIT_SHAPE * (1 + (digitCount(amount) - 1) * DIGIT_ADVANCE)

    /** A picture and a number for each, two in a row */
    private fun addNumbers(batch: BillboardBatch, stats: Stats) {
        val shown = Stat.entries.filter { stats[it] >= 1f }
        val rows = (shown.size + 1) / 2
        for (row in 0 until rows) {
            val pair = shown.subList(row * 2, min(shown.size, row * 2 + 2))
            var left = -pair.sumOf { widthOf(stats[it].toInt()).toDouble() }.toFloat() / 2
            val up = LARGE_UP + (rows - 1 - 2 * row) * LARGE * 0.5f
            for (stat in pair) {
                val amount = min(stats[stat].toInt(), 999)
                batch.add(icons[stat.ordinal], left + LARGE / 2, up, LARGE, LARGE)
                batch.addNumber(amount, left + LARGE * OVERLAP, up, LARGE * 0.81f)
                left += widthOf(amount)
            }
        }
    }

    private fun widthOf(amount: Int) = LARGE * OVERLAP + numberWidth(amount, LARGE * 0.81f)

    /** As many pictures as there is of it, up to four, side by side with the others */
    private fun addStacks(batch: BillboardBatch, stats: Stats) {
        val shown = Stat.entries.filter { stats[it] >= 1f }
        fun columns(amount: Int) = if (amount in 3..4) 2 else 1
        fun width(amount: Int) = if (amount > 4) SMALL * 1.7f else SMALL * columns(amount)
        var left = -shown.sumOf { width(stats[it].toInt()).toDouble() }.toFloat() / 2
        for (stat in shown) {
            val amount = min(stats[stat].toInt(), 999)
            val icon = icons[stat.ordinal]
            if (amount > 4) {
                val size = SMALL * 1.6f
                batch.add(icon, left + size / 2, SMALL_UP, size, size)
                batch.addNumber(amount, left + size * 0.55f, SMALL_UP - size * 0.28f, size * 0.62f)
            } else {
                val columns = columns(amount)
                val rows = (amount + columns - 1) / columns
                for (i in 0 until amount) {
                    val row = (amount - 1 - i) / columns // from below, so that three have one on top
                    val inRow = min(columns, amount - row * columns)
                    val column = (amount - 1 - i) % columns
                    val right = left + width(amount) / 2 + (column - (inRow - 1) / 2f) * SMALL
                    batch.add(icon, right, SMALL_UP + (row - (rows - 1) / 2f) * SMALL, SMALL, SMALL)
                }
            }
            left += width(amount)
        }
    }

    /** What the tile gives most of, if that is more than any tile gives. Food last, as it is the most common. */
    private fun addBest(batch: BillboardBatch, stats: Stats) {
        var best: Stat? = null
        for (stat in Stat.entries) {
            if (stats[stat] < WORTH_SEEING) continue
            if (best == null || stats[stat] > stats[best] || stats[stat] == stats[best] && best == Stat.Food) best = stat
        }
        if (best == null) return
        val amount = min(stats[best].toInt(), 999)
        val left = -(FAR * OVERLAP + numberWidth(amount, FAR * 0.9f)) / 2
        batch.add(icons[best.ordinal], left + FAR / 2, 0.05f, FAR, FAR)
        batch.addNumber(amount, left + FAR * OVERLAP, 0.05f, FAR * 0.9f)
    }

    /** @return number of draw calls. The shader must be ready to use. */
    fun draw(shader: ShaderProgram, camera: Map3DCamera, zoom: Float): Int {
        if (style == Style.Hidden) return 0
        var drawCalls = 0
        // On the screen they grow more slowly than the land
        shader.setUniformf("u_size", zoom.pow(-0.65f))
        val nearness = smoothStep(FAR_BELOW_ZOOM, FAR_BELOW_ZOOM + 0.07f, zoom)
        for (isFar in FAR_AND_NEAR) {
            val alpha = if (isFar) max(0f, 1 - 2 * nearness) else max(0f, 2 * nearness - 1)
            if (alpha < 0.05f) continue
            shader.setUniformf("u_alpha", alpha)
            for (i in cells.indices) {
                val cell = cells[i]
                // Where the world wraps around, a second copy may be in view
                for (copy in -1..1) {
                    if (copy != 0 && grid.wrapWidth == 0f) continue
                    val offset = copy * grid.wrapWidth
                    if (!camera.isVisible(cell.x + offset, cell.z, cell.halfWidth, cell.halfDepth)) continue
                    if (cell.isStale) fill(cell)
                    if (cell.isEmpty) continue
                    shader.setUniformf("u_offsetX", offset)
                    drawCalls += (if (isFar) cell.far else cell.near).draw(shader)
                }
            }
        }
        shader.setUniformf("u_size", 1f)
        shader.setUniformf("u_alpha", 1f)
        shader.setUniformf("u_offsetX", 0f)
        return drawCalls
    }

    override fun dispose() {
        for (cell in cells) {
            cell.near.dispose()
            cell.far.dispose()
        }
    }

    private companion object {
        /** World units. Larger ones save draw calls, smaller ones work. */
        private const val CELL_SIZE = 24f
        // Sizes of the pictures at zoom 1, in world units
        private const val LARGE = 0.65f
        private const val SMALL = 0.29f
        private const val FAR = 0.68f
        private const val SMALL_UP = -0.42f
        /** Below the marks of tiles that are being worked */
        private const val LARGE_UP = -0.20f
        /** Where the number begins, in widths of the picture */
        private const val OVERLAP = 0.85f
        /** Width of a digit's picture in heights, and how much of that the next one is further on, as their outlines overlap */
        private const val DIGIT_SHAPE = 60f / 84f
        private const val DIGIT_ADVANCE = 0.66f
        /** In front of trees and hills */
        private const val TOWARDS_EYE = 2f
        private const val FAR_BELOW_ZOOM = 0.76f
        private const val WORTH_SEEING = 2f
        /** How far from a city its people work */
        private const val WORK_RANGE = 3
        private val FAR_AND_NEAR = booleanArrayOf(true, false)
    }
}
