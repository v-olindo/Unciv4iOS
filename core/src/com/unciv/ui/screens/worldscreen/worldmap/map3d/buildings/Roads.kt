package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import kotlin.math.atan2
import kotlin.math.hypot

/** Roads and railways: textured ribbons that bend through a tile. Each tile draws its own part, up to the middle of its edges, where every road runs straight across. */
internal class Roads(private val ground: GroundBatch) {

    /**
     *  @param sides The tile's sides it leads to
     *  @param startAt If given, all of them begin that far from the middle, by direction: at the edge of a city
     */
    fun add(tile: Int, sides: List<Int>, isRailroad: Boolean, startAt: ((Float) -> Float)?) {
        if (startAt == null && sides.size == 2) {
            // Passing through, it takes the bend in a curve
            val xs = FloatArray(STEPS + 1) { bend(NEIGHBOR_X, sides, it) }
            val zs = FloatArray(STEPS + 1) { bend(NEIGHBOR_Z, sides, it) }
            return ribbon(tile, xs, zs, isRailroad)
        }
        for (k in sides) {
            val endX = NEIGHBOR_X[k] / 2
            val endZ = NEIGHBOR_Z[k] / 2
            val start = if (startAt == null) 0f else startAt(atan2(endZ, endX)) / hypot(endX, endZ)
            if (start > 0.97f) continue
            ribbon(tile, FloatArray(STEPS / 2 + 1) { endX * (start + (1 - start) * it * 2 / STEPS) }, FloatArray(STEPS / 2 + 1) { endZ * (start + (1 - start) * it * 2 / STEPS) }, isRailroad)
        }
    }

    private fun bend(neighbor: FloatArray, sides: List<Int>, step: Int): Float {
        val t = step / STEPS.toFloat()
        return neighbor[sides[0]] / 2 * (1 - t) * (1 - t) + neighbor[sides[1]] / 2 * t * t
    }

    private fun ribbon(tile: Int, xs: FloatArray, zs: FloatArray, isRailroad: Boolean) {
        val columns = ACROSS.size
        if (!ground.hasRoomFor(xs.size * columns)) return
        val strip = Prefabs.strip(if (isRailroad) "rails" else "road")
        val half = if (isRailroad) 0.105f else 0.115f
        var u = 0f
        var first = 0
        for (i in xs.indices) {
            val before = maxOf(0, i - 1)
            val after = minOf(xs.size - 1, i + 1)
            val dx = xs[after] - xs[before]
            val dz = zs[after] - zs[before]
            val length = hypot(dx, dz).coerceAtLeast(0.0001f)
            if (i > 0) u += hypot(xs[i] - xs[i - 1], zs[i] - zs[i - 1]) * GroundBatch.repeatsPerUnit(half * 2)
            for (c in 0 until columns) {
                val side = (ACROSS[c] - 0.5f) * 2 * half
                // Worn into the grass at its edges
                val id = ground.vertex(tile, xs[i] - dz / length * side, zs[i] + dx / length * side, strip, u, ACROSS[c], PAINT, if (c == 0 || c == columns - 1) 0f else 1f, 0.004f)
                if (i == 0 && c == 0) first = id
            }
        }
        for (i in 0 until xs.size - 1) for (c in 0 until columns - 1) {
            val a = first + i * columns + c
            ground.triangle(a, a + 1, a + columns)
            ground.triangle(a + 1, a + columns + 1, a + columns)
        }
    }

    companion object {
        /** A place on a road that passes through a tile from one side to another, 0 to 1 along it */
        fun bend(sides: List<Int>, t: Float) = floatArrayOf(
            NEIGHBOR_X[sides[0]] / 2 * (1 - t) * (1 - t) + NEIGHBOR_X[sides[1]] / 2 * t * t, NEIGHBOR_Z[sides[0]] / 2 * (1 - t) * (1 - t) + NEIGHBOR_Z[sides[1]] / 2 * t * t
        )

        private const val STEPS = 12
        private val ACROSS = floatArrayOf(0f, 0.16f, 0.84f, 1f)
        private val PAINT = Paint(1f, 1f, 1f)
    }
}
