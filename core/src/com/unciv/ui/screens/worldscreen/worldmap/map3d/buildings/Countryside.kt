package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.round

/**
 *  Divides the whole world into plots of land, about ten to a tile, that know nothing of hexagons. Whoever works a tile works the plots whose middle lies
 *  in it. So the fields of farms next to each other run on without a gap, and the edge of cultivated land is that of its last fields.
 *
 *  A lattice bent by slow noise, so that its lines turn this way and that. A pure function of the place; it closes where the world wraps around.
 */
class Countryside(private val grid: HexGrid3D) {
    private val columns = if (grid.wrapWidth > 0f) max(1, round(grid.wrapWidth / WIDTH).toInt()) else 0
    private val width = if (columns > 0) grid.wrapWidth / columns else WIDTH
    private val period = if (columns > 0) max(1, round(grid.wrapWidth * BEND_FREQUENCY).toInt()) else 0
    private val bendX = if (columns > 0) period / grid.wrapWidth else BEND_FREQUENCY

    /** Corners in the order back left, back right, front right, front left, in world coordinates close to the tile asked for */
    class Plot(val column: Int, val row: Int, val x: FloatArray, val z: FloatArray) {
        val middleX get() = (x[0] + x[1] + x[2] + x[3]) / 4
        val middleZ get() = (z[0] + z[1] + z[2] + z[3]) / 4
        val width get() = (hypot(x[1] - x[0], z[1] - z[0]) + hypot(x[2] - x[3], z[2] - z[3])) / 2
        val depth get() = (hypot(x[3] - x[0], z[3] - z[0]) + hypot(x[2] - x[1], z[2] - z[1])) / 2

        /** A place in it: [s] 0 to 1 from left to right, [t] 0 to 1 from back to front */
        fun xAt(s: Float, t: Float) = (x[0] * (1 - s) + x[1] * s) * (1 - t) + (x[3] * (1 - s) + x[2] * s) * t
        fun zAt(s: Float, t: Float) = (z[0] * (1 - s) + z[1] * s) * (1 - t) + (z[3] * (1 - s) + z[2] * s) * t
    }

    /** Where two boundaries cross. On a wrapping map [column] may be any number, and the place is that far away. */
    private fun crossing(column: Int, row: Int, out: FloatArray, outZ: FloatArray, at: Int) {
        val x = column * width
        val z = row * DEPTH
        val key = if (columns > 0) column.mod(columns) else column
        out[at] = x + (Noise3D.value(x * bendX, z * BEND_FREQUENCY, 211, period) - 0.5f) * BEND + (Noise3D.hash(key, row, 213) - 0.5f) * SHAKE
        outZ[at] = z + (Noise3D.value(x * bendX, z * BEND_FREQUENCY, 212, period) - 0.5f) * BEND + (Noise3D.hash(key, row, 214) - 0.5f) * SHAKE
    }

    private fun plot(column: Int, row: Int): Plot {
        val x = FloatArray(4)
        val z = FloatArray(4)
        crossing(column, row, x, z, 0)
        crossing(column + 1, row, x, z, 1)
        crossing(column + 1, row + 1, x, z, 2)
        crossing(column, row + 1, x, z, 3)
        return Plot(if (columns > 0) column.mod(columns) else column, row, x, z)
    }

    /** The tile a plot belongs to, or -1 outside the map */
    private fun tileOf(plot: Plot): Int = tileAt(plot.middleX, plot.middleZ)
    /** As [HexGrid3D.tileAt], also for places written down with another turn around the world */
    fun tileAt(x: Float, z: Float): Int {
        val tile = grid.tileAt(x, z)
        if (tile >= 0 || grid.wrapWidth == 0f) return tile
        return max(grid.tileAt(x - grid.wrapWidth, z), grid.tileAt(x + grid.wrapWidth, z))
    }

    fun plotsOf(tile: Int): List<Plot> {
        val reach = 1f + BEND / 2 + SHAKE
        val found = ArrayList<Plot>()
        for (row in floor((grid.z[tile] - reach) / DEPTH).toInt()..floor((grid.z[tile] + reach) / DEPTH).toInt())
            for (column in floor((grid.x[tile] - reach) / width).toInt()..floor((grid.x[tile] + reach) / width).toInt()) {
                val plot = plot(column, row)
                if (tileOf(plot) == tile) found.add(plot)
            }
        return found
    }

    /** The tile to which the plot on one side belongs: 0 behind, 1 right, 2 in front, 3 left */
    fun tileBeside(plot: Plot, side: Int, tile: Int): Int {
        // Back from the counted column to the copy next to the tile
        val column = if (columns == 0) plot.column else plot.column + round((grid.x[tile] / width - plot.column) / columns).toInt() * columns
        return tileOf(plot(column + SIDE_COLUMN[side], plot.row + SIDE_ROW[side]))
    }

    /** Always the same number between 0 and 1 for the same plot and [purpose] */
    fun chance(plot: Plot, purpose: Int) = Noise3D.hash(plot.column, plot.row, 220 + purpose)
    /** The same for a block of plots, two by two */
    fun chanceOfBlock(plot: Plot, purpose: Int) = Noise3D.hash(plot.column shr 1, plot.row shr 1, 260 + purpose)
    /** For a boundary, the same from both sides */
    fun chanceOfSide(plot: Plot, side: Int, purpose: Int): Float {
        val column = if (side == 1) plot.column + 1 else plot.column
        val row = if (side == 2) plot.row + 1 else plot.row
        return Noise3D.hash(if (columns > 0) column.mod(columns) else column, row, 300 + 2 * purpose + side % 2)
    }

    /**
     *  How wide the ditch along one side of a plot is: 0 none, 1 a canal, less for a branch of it. Only for sides 0 (back) and 3 (left), as the others belong to the next plot.
     *  Canals run from left to right for a few plots, not always at the same distance, and branches lead from them to the fields in front.
     */
    fun canal(plot: Plot, side: Int): Float {
        if (side == 0) return if (hasCanal(plot.column, plot.row)) 1f else 0f
        if (Noise3D.hash(plot.column, plot.row, 291) > 0.30f) return 0f
        // From the canal behind, or on from there
        if (hasCanal(plot.column, plot.row) || hasCanal(plot.column - 1, plot.row)) return 0.62f
        val isBeyond = hasCanal(plot.column, plot.row - 1) || hasCanal(plot.column - 1, plot.row - 1)
        return if (isBeyond && Noise3D.hash(plot.column, plot.row - 1, 291) <= 0.30f) 0.5f else 0f
    }

    private fun hasCanal(column: Int, row: Int): Boolean {
        val key = if (columns > 0) column.mod(columns) else column
        // Stretches of five plots, that begin somewhere else in every row
        val stretch = (key + (Noise3D.hash(0, row, 292) * 5).toInt()).floorDiv(5)
        fun isWanted(row: Int) = Noise3D.hash(stretch, row, 293) < 0.60f
        // Seldom two close to each other, and here and there one ends early
        return isWanted(row) && !(isWanted(row - 1) && Noise3D.hash(stretch, row, 295) < 0.75f) && Noise3D.hash(key, row, 294) > 0.10f
    }

    companion object {
        const val WIDTH = 0.54f
        const val DEPTH = 0.46f
        /** How far the lines wander from where they would be on squared paper */
        private const val BEND = 1.0f
        private const val BEND_FREQUENCY = 0.21f
        private const val SHAKE = 0.08f
        private val SIDE_COLUMN = intArrayOf(0, 1, 0, -1)
        private val SIDE_ROW = intArrayOf(-1, 0, 1, 0)
    }
}
