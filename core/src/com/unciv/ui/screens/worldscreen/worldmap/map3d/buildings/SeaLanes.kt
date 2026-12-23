package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import java.util.PriorityQueue

/**
 *  Where merchants sail: from each harbour to the two nearest ones of the same owner that can be reached over the sea. Rather in the open than along a shore,
 *  and never over land or ice.
 *  @param isSea Whether ships can be on a tile, and we know that it is there
 *  @param isBusy Whether others fish or drill there, so that there is less room
 */
internal class SeaLanes(private val grid: HexGrid3D, private val isSea: (tile: Int) -> Boolean, private val isBusy: (tile: Int) -> Boolean) {
    /** The tile before a harbour, on the side where its quay is. -1 if there is none. */
    fun roadstead(city: Int): Int = QUAY_SIDES.firstOrNull { k -> grid.neighbors[city * 6 + k].let { it >= 0 && isSea(it) } }?.let { grid.neighbors[city * 6 + it] } ?: -1

    private class Step(val tile: Int, val cost: Float)

    /** The ways to the nearest of [others], as tiles from city to city */
    fun from(city: Int, others: List<Int>): List<IntArray> {
        val start = roadstead(city)
        if (start < 0) return emptyList()
        val goals = HashMap<Int, Int>()
        for (other in others) roadstead(other).let { if (it >= 0 && it != start) goals[it] = other }
        val costs = HashMap<Int, Float>()
        val before = HashMap<Int, Int>()
        val open = PriorityQueue<Step>(64) { a, b -> a.cost.compareTo(b.cost) }
        costs[start] = 0f
        open.add(Step(start, 0f))
        val found = ArrayList<IntArray>()
        while (open.isNotEmpty() && found.size < NEAREST) {
            val step = open.poll()!!
            if (step.cost > costs.getValue(step.tile)) continue
            val goal = goals[step.tile]
            if (goal != null) {
                val way = arrayListOf(goal, step.tile)
                while (way.last() != start) way.add(before.getValue(way.last()))
                way.add(city)
                way.reverse()
                found.add(way.toIntArray())
            }
            for (k in 0 until 6) {
                val beside = grid.neighbors[step.tile * 6 + k]
                if (beside < 0 || !isSea(beside)) continue
                val cost = step.cost + 1f + (if (isInshore(beside)) INSHORE else 0f) + if (isBusy(beside)) BUSY else 0f
                if (cost > LONGEST || cost >= (costs[beside] ?: Float.MAX_VALUE)) continue
                costs[beside] = cost
                before[beside] = step.tile
                open.add(Step(beside, cost))
            }
        }
        return found
    }

    private fun isInshore(tile: Int) = (0 until 6).any { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && !isSea(it) } }

    /** x, y, z and the direction, five numbers for each point, in one curve from quay to quay */
    fun line(way: IntArray): FloatArray {
        val sides = IntArray(way.size - 1) { i -> (0 until 6).first { grid.neighbors[way[i] * 6 + it] == way[i + 1] } }
        val line = ArrayList<Float>()
        var x = grid.x[way[0]]
        for (i in 1 until way.size - 1) {
            // Copies of the world lie side by side: go on from the last tile
            x += NEIGHBOR_X[sides[i - 1]]
            val z = grid.z[way[i]]
            val ax = -NEIGHBOR_X[sides[i - 1]] / 2
            val az = -NEIGHBOR_Z[sides[i - 1]] / 2
            val bx = NEIGHBOR_X[sides[i]] / 2
            val bz = NEIGHBOR_Z[sides[i]] / 2
            for (n in (if (i == 1) 0 else 1)..STEPS) {
                val t = n / STEPS.toFloat()
                val a = (1 - t) * (1 - t)
                val b = t * t
                line.add(x + ax * a + bx * b)
                line.add(0f)
                line.add(z + az * a + bz * b)
                val dx = -2 * (1 - t) * ax + 2 * t * bx
                val dz = -2 * (1 - t) * az + 2 * t * bz
                val length = kotlin.math.hypot(dx, dz).coerceAtLeast(0.0001f)
                line.add(dx / length)
                line.add(dz / length)
            }
        }
        return line.toFloatArray()
    }

    companion object {
        /** In this order a city looks for the sea to build its harbour, see CityBuilder.harbour */
        val QUAY_SIDES = intArrayOf(5, 3, 4, 0, 2, 1)
        private const val NEAREST = 2
        /** In tiles, along a shore a little more */
        private const val LONGEST = 30f
        private const val INSHORE = 0.35f
        private const val BUSY = 1.5f
        private const val STEPS = 8
    }
}
