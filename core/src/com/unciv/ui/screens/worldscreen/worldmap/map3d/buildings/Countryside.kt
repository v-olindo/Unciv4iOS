package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.utils.LongMap
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.round
import kotlin.math.sin

/**
 *  Divides the whole world into plots of land, about ten to a tile, that know nothing of hexagons. Whoever works a tile works the plots whose middle lies
 *  in it. So the fields of farms next to each other run on without a gap, and the edge of cultivated land is that of its last fields.
 *
 *  The land was divided block by block, each a few tiles wide: within one all plots are rectangles of one size and direction, and the next has another.
 *  Only on hills and along rivers, where [field] says so, the corners are out of line. A pure function of the place; it closes where the world wraps around.
 */
class Countryside(private val grid: HexGrid3D, private val field: TerrainField? = null) {
    private val blocksAround = if (grid.wrapWidth > 0f) max(1, round(grid.wrapWidth / BLOCK_WIDTH).toInt()) else 0
    private val blockWidth = if (blocksAround > 0) grid.wrapWidth / blocksAround else BLOCK_WIDTH

    /** The land around a point ([x], [z]) that is closer to it than to any other. [column] is not limited on a wrapping map: the block is that far away. */
    internal inner class Block(val column: Int, val row: Int) {
        val key = if (blocksAround > 0) column.mod(blocksAround) else column
        val x = (column + 0.5f + (Noise3D.hash(key, row, 211) - 0.5f) * 0.7f) * blockWidth
        val z = (row + 0.5f + (Noise3D.hash(key, row, 212) - 0.5f) * 0.7f) * BLOCK_DEPTH
        private val turn = (Noise3D.hash(key, row, 213) - 0.5f) * 2 * MOST_TURNED
        val cos = cos(turn)
        val sin = sin(turn)
        /** Of its plots */
        val width = WIDTH * (0.88f + 0.24f * Noise3D.hash(key, row, 214))
        val depth = DEPTH * (0.88f + 0.24f * Noise3D.hash(key, row, 215))

        fun u(x: Float, z: Float) = (x - this.x) * cos - (z - this.z) * sin
        fun v(x: Float, z: Float) = (x - this.x) * sin + (z - this.z) * cos
        fun worldX(u: Float, v: Float) = x + u * cos + v * sin
        fun worldZ(u: Float, v: Float) = z - u * sin + v * cos
    }

    /** Corners in the order back left, back right, front right, front left, in world coordinates close to the tile asked for */
    class Plot internal constructor(val column: Int, val row: Int, val x: FloatArray, val z: FloatArray, internal val block: Block? = null) {
        val middleX get() = (x[0] + x[1] + x[2] + x[3]) / 4
        val middleZ get() = (z[0] + z[1] + z[2] + z[3]) / 4
        val width get() = (hypot(x[1] - x[0], z[1] - z[0]) + hypot(x[2] - x[3], z[2] - z[3])) / 2
        val depth get() = (hypot(x[3] - x[0], z[3] - z[0]) + hypot(x[2] - x[1], z[2] - z[1])) / 2

        /** A place in it: [s] 0 to 1 from left to right, [t] 0 to 1 from back to front */
        fun xAt(s: Float, t: Float) = (x[0] * (1 - s) + x[1] * s) * (1 - t) + (x[3] * (1 - s) + x[2] * s) * t
        fun zAt(s: Float, t: Float) = (z[0] * (1 - s) + z[1] * s) * (1 - t) + (z[3] * (1 - s) + z[2] * s) * t

        /** The part between four such places, in the order of the corners */
        internal fun part(s0: Float, t0: Float, s1: Float, t1: Float, s2: Float, t2: Float, s3: Float, t3: Float) =
            Plot(column, row, floatArrayOf(xAt(s0, t0), xAt(s1, t1), xAt(s2, t2), xAt(s3, t3)), floatArrayOf(zAt(s0, t0), zAt(s1, t1), zAt(s2, t2), zAt(s3, t3)), block)
    }

    /** Not a HashMap: to that, all keys with the same column xor row look alike, and it would make 13 MB of garbage finding them for one view of a late game */
    private val blocks = LongMap<Block>()
    private fun block(column: Int, row: Int): Block {
        val key = (column.toLong() shl 32) or (row.toLong() and 0xFFFFFFFFL)
        return blocks.get(key) ?: Block(column, row).also { blocks.put(key, it) }
    }

    internal fun blockAt(x: Float, z: Float): Block {
        val column = floor(x / blockWidth).toInt()
        val row = floor(z / BLOCK_DEPTH).toInt()
        var best = block(column, row)
        var least = Float.MAX_VALUE
        for (i in -1..1) for (j in -1..1) {
            val block = block(column + i, row + j)
            val distance = (x - block.x) * (x - block.x) + (z - block.z) * (z - block.z)
            if (distance < least) {
                least = distance
                best = block
            }
        }
        return best
    }

    /** Whether the land and not the surveyor decides where fields end */
    private fun isRough(x: Float, z: Float): Boolean {
        if (field == null) return false
        val tile = tileAt(x, z)
        return tile >= 0 && (field.isHill(tile) || field.hasRiver(tile))
    }

    /** @return null if this place in the block's lattice lies in another block */
    private fun plot(block: Block, column: Int, row: Int): Plot? {
        val middleX = block.worldX((column + 0.5f) * block.width, (row + 0.5f) * block.depth)
        val middleZ = block.worldZ((column + 0.5f) * block.width, (row + 0.5f) * block.depth)
        if (blockAt(middleX, middleZ) !== block) return null
        // Numbered so that no two blocks share any, and that pairs stay pairs
        val key = block.key * 64 + column + 32
        val rowKey = block.row * 64 + row + 32
        val x = FloatArray(4)
        val z = FloatArray(4)
        for (i in 0 until 4) {
            val right = if (i == 1 || i == 2) 1 else 0
            val front = if (i >= 2) 1 else 0
            x[i] = block.worldX((column + right) * block.width, (row + front) * block.depth)
            z[i] = block.worldZ((column + right) * block.width, (row + front) * block.depth)
            if (isRough(x[i], z[i])) {
                x[i] += (Noise3D.hash(key + right, rowKey + front, 216) - 0.5f) * SHAKE
                z[i] += (Noise3D.hash(key + right, rowKey + front, 217) - 0.5f) * SHAKE
            }
        }
        trim(block, x, z)
        // A corner that is left between two blocks is not worth a plough
        if ((0 until 4).any { hypot(x[(it + 1) % 4] - x[it], z[(it + 1) % 4] - z[it]) < NARROWEST }) return null
        return Plot(key, rowKey, x, z, block)
    }

    /** Cuts off what lies in the next block, so that a balk is left between them: corners there move back along the side that is cut the least */
    private fun trim(block: Block, x: FloatArray, z: FloatArray) {
        for (i in 0 until 4) {
            val other = blockAt(x[i], z[i])
            if (other === block) continue
            fun inside(x: Float, z: Float) = ((x - other.x) * (x - other.x) + (z - other.z) * (z - other.z) - (x - block.x) * (x - block.x) - (z - block.z) * (z - block.z)) / (2 * hypot(other.x - block.x, other.z - block.z)) - BALK
            val out = inside(x[i], z[i])
            var bestT = 2f
            var bestX = 0f
            var bestZ = 0f
            for (j in intArrayOf((i + 1) % 4, (i + 3) % 4)) {
                val there = inside(x[j], z[j])
                if (there <= 0f) continue
                val t = -out / (there - out)
                if (t >= bestT) continue
                bestT = t
                bestX = mix(x[i], x[j], t)
                bestZ = mix(z[i], z[j], t)
            }
            if (bestT > 1f) {
                bestX = mix(x[i], (x[0] + x[1] + x[2] + x[3]) / 4, 0.5f)
                bestZ = mix(z[i], (z[0] + z[1] + z[2] + z[3]) / 4, 0.5f)
            }
            x[i] = bestX
            z[i] = bestZ
        }
    }

    /** As [HexGrid3D.tileAt], also for places written down with another turn around the world */
    fun tileAt(x: Float, z: Float): Int {
        val tile = grid.tileAt(x, z)
        if (tile >= 0 || grid.wrapWidth == 0f) return tile
        return max(grid.tileAt(x - grid.wrapWidth, z), grid.tileAt(x + grid.wrapWidth, z))
    }

    /** The tile a place in the lattice belongs to, or -1 outside the map */
    private fun tileOf(block: Block, column: Int, row: Int) =
        tileAt(block.worldX((column + 0.5f) * block.width, (row + 0.5f) * block.depth), block.worldZ((column + 0.5f) * block.width, (row + 0.5f) * block.depth))

    fun plotsOf(tile: Int): List<Plot> {
        val found = ArrayList<Plot>()
        val around = LinkedHashSet<Block>()
        for (i in -2..2) for (j in -2..2) around.add(blockAt(grid.x[tile] + i * 0.5f, grid.z[tile] + j * 0.45f))
        for (block in around) {
            val x = grid.x[tile] - block.x
            val z = grid.z[tile] - block.z
            val u = x * block.cos - z * block.sin
            val v = x * block.sin + z * block.cos
            for (row in floor((v - 1) / block.depth).toInt()..floor((v + 1) / block.depth).toInt())
                for (column in floor((u - 1) / block.width).toInt()..floor((u + 1) / block.width).toInt())
                    if (tileOf(block, column, row) == tile) plot(block, column, row)?.let { found.add(it) }
        }
        return found
    }

    /** The tile to which the plot on one side belongs: 0 behind, 1 right, 2 in front, 3 left. -1 if nothing follows there, or another block. */
    fun tileBeside(plot: Plot, side: Int): Int {
        val block = plot.block ?: return -1
        val column = plot.column - block.key * 64 - 32 + SIDE_COLUMN[side]
        val row = plot.row - block.row * 64 - 32 + SIDE_ROW[side]
        val x = block.worldX((column + 0.5f) * block.width, (row + 0.5f) * block.depth)
        val z = block.worldZ((column + 0.5f) * block.width, (row + 0.5f) * block.depth)
        return if (blockAt(x, z) === block) tileAt(x, z) else -1
    }

    /** Direction of the fields around a place, as an angle for models */
    fun turnAt(x: Float, z: Float) = blockAt(x, z).let { kotlin.math.atan2(it.sin, it.cos) }

    /** Always the same number between 0 and 1 for the same plot and [purpose] */
    fun chance(plot: Plot, purpose: Int) = Noise3D.hash(plot.column, plot.row, 220 + purpose)
    /** The same for a block of plots, two by two */
    fun chanceOfBlock(plot: Plot, purpose: Int) = Noise3D.hash(plot.column shr 1, plot.row shr 1, 260 + purpose)
    /** For a boundary, the same from both sides */
    fun chanceOfSide(plot: Plot, side: Int, purpose: Int): Float {
        val column = if (side == 1) plot.column + 1 else plot.column
        val row = if (side == 2) plot.row + 1 else plot.row
        return Noise3D.hash(column, row, 300 + 2 * purpose + side % 2)
    }

    /** Null where nobody knows the land */
    internal val irrigation by lazy(LazyThreadSafetyMode.NONE) { field?.let { Irrigation(grid, it, this) } }

    companion object {
        private const val WIDTH = 0.54f
        private const val DEPTH = 0.46f
        /** About three tiles */
        private const val BLOCK_WIDTH = 5.4f
        private const val BLOCK_DEPTH = 4.8f
        /** Radians to either side */
        private const val MOST_TURNED = 0.44f
        /** Left free between two blocks, on each side */
        private const val BALK = 0.03f
        private const val NARROWEST = 0.20f
        private const val SHAKE = 0.20f
        private val SIDE_COLUMN = intArrayOf(0, 1, 0, -1)
        private val SIDE_ROW = intArrayOf(-1, 0, 1, 0)
    }
}
