package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import java.util.PriorityQueue
import kotlin.math.hypot
import kotlin.math.min

/**
 *  Where merchants sail: from each harbour to the two nearest ones of the same owner that can be reached over the sea. Rather in the open than along a shore,
 *  and never over land or ice.
 *  @param isSea Whether ships can be on a tile, and we know that it is there
 *  @param isBusy Whether others fish or drill there, so that there is less room
 */
internal class SeaLanes(private val grid: HexGrid3D, private val isSea: (tile: Int) -> Boolean, private val isBusy: (tile: Int) -> Boolean) {
    /** The tile before a harbour, on the side where its quay is. -1 if there is none. */
    fun roadstead(city: Int): Int = QUAY_SIDES.firstOrNull { k -> grid.neighbors[city * 6 + k].let { it >= 0 && isSea(it) } }?.let { grid.neighbors[city * 6 + it] } ?: -1

    /** By tile, how many tiles away the nearest one is that is no sea, up to [WELL_OFF]; 0 for those themselves */
    private val off = IntArray(grid.size) { if (isSea(it)) WELL_OFF else 0 }.also { off ->
        for (distance in 0 until WELL_OFF - 1) for (tile in off.indices) if (off[tile] == distance)
            for (k in 0 until 6) grid.neighbors[tile * 6 + k].let { if (it >= 0 && off[it] > distance + 1) off[it] = distance + 1 }
    }

    /** What a tile costs those who sail through it. Never asked for one that is no sea. */
    private fun cost(tile: Int) = 1f + NEAR_SHORE[off[tile]] + if (isBusy(tile)) BUSY else 0f

    private class Step(val tile: Int, val cost: Float)

    /** The ways to the [nearest] of [others], as tiles from city to city. None is longer than [longest], in what [cost] says of its tiles. */
    fun from(city: Int, others: List<Int>, nearest: Int = NEAREST, longest: Float = LONGEST): List<IntArray> {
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
        while (open.isNotEmpty() && found.size < nearest) {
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
                val cost = step.cost + cost(beside)
                if (cost > longest || cost >= (costs[beside] ?: Float.MAX_VALUE)) continue
                costs[beside] = cost
                before[beside] = step.tile
                open.add(Step(beside, cost))
            }
        }
        return found
    }

    /** x, y, z and the direction, five numbers for each point, in one curve from quay to quay: straight where the sea is open, in a wide bend around what is in the way */
    fun line(way: IntArray): FloatArray {
        val sides = IntArray(way.size - 1) { i -> (0 until 6).first { grid.neighbors[way[i] * 6 + it] == way[i + 1] } }
        // Copies of the world lie side by side: go on from the last tile
        val xs = FloatArray(way.size)
        val zs = FloatArray(way.size) { grid.z[way[it]] }
        xs[0] = grid.x[way[0]]
        for (i in 1 until way.size) xs[i] = xs[i - 1] + NEIGHBOR_X[sides[i - 1]]
        val last = way.size - 1
        val places = ArrayList<FloatArray>()
        places.add(floatArrayOf((xs[0] + xs[1]) / 2, (zs[0] + zs[1]) / 2))
        var at = 1
        places.add(floatArrayOf(xs[1], zs[1]))
        while (at < last - 1) {
            var next = last - 1
            while (next > at + 1) {
                val along = (at until next).sumOf { ((cost(way[it]) + cost(way[it + 1])) / 2).toDouble() }.toFloat()
                if (straightCost(xs[at], zs[at], xs[next], zs[next]) <= along * 1.02f) break
                next--
            }
            at = next
            places.add(floatArrayOf(xs[at], zs[at]))
        }
        places.add(floatArrayOf((xs[last - 1] + xs[last]) / 2, (zs[last - 1] + zs[last]) / 2))
        return smooth(places)
    }

    private fun tileAt(x: Float, z: Float) = grid.tileAt(grid.wrapNear(x, (grid.minX + grid.maxX) / 2), z)

    /** Whether ships that go there and back have room on both sides */
    private fun isClear(x: Float, z: Float, dx: Float, dz: Float) = floatArrayOf(-ROOM, 0f, ROOM).all { aside -> tileAt(x - dz * aside, z + dx * aside).let { it >= 0 && off[it] > 0 } }

    /** In tiles as [cost] has them, or more than anything if there is no way */
    private fun straightCost(x0: Float, z0: Float, x1: Float, z1: Float): Float {
        val length = hypot(x1 - x0, z1 - z0)
        val count = (length / 0.2f).toInt() + 1
        var sum = 0f
        for (i in 0..count) {
            val x = x0 + (x1 - x0) * i / count
            val z = z0 + (z1 - z0) * i / count
            if (!isClear(x, z, (x1 - x0) / length, (z1 - z0) / length)) return Float.MAX_VALUE
            sum += cost(tileAt(x, z))
        }
        return sum / (count + 1) * length / HexGrid3D.SQRT3
    }

    private fun smooth(places: List<FloatArray>): FloatArray {
        val line = ArrayList<Float>()
        fun add(x: Float, z: Float, dx: Float, dz: Float) {
            // Where one curve ends and the next begins there would be the same point twice
            if (line.size >= 5 && hypot(line[line.size - 5] - x, line[line.size - 3] - z) < 0.02f) return
            val length = hypot(dx, dz).coerceAtLeast(0.0001f)
            line.add(x); line.add(0f); line.add(z); line.add(dx / length); line.add(dz / length)
        }
        fun straight(x0: Float, z0: Float, x1: Float, z1: Float) {
            val count = (hypot(x1 - x0, z1 - z0) / SPACING).toInt() + 1
            for (i in 0..count) add(x0 + (x1 - x0) * i / count, z0 + (z1 - z0) * i / count, x1 - x0, z1 - z0)
        }
        var fromX = places[0][0]
        var fromZ = places[0][1]
        for (n in 1 until places.size - 1) {
            val (x, z) = places[n]
            val backX = places[n - 1][0] - x
            val backZ = places[n - 1][1] - z
            val aheadX = places[n + 1][0] - x
            val aheadZ = places[n + 1][1] - z
            val back = hypot(backX, backZ)
            val ahead = hypot(aheadX, aheadZ)
            // The first and last leg belong to one bend alone, of the others each has half
            var cut = min(min(back * if (n == 1) 0.9f else 0.5f, ahead * if (n == places.size - 2) 0.9f else 0.5f), WIDEST)
            fun point(t: Float, action: (Float, Float, Float, Float) -> Unit) {
                val ax = backX / back * cut
                val az = backZ / back * cut
                val bx = aheadX / ahead * cut
                val bz = aheadZ / ahead * cut
                val a = (1 - t) * (1 - t)
                action(x + ax * a + bx * t * t, z + az * a + bz * t * t, -2 * (1 - t) * ax + 2 * t * bx, -2 * (1 - t) * az + 2 * t * bz)
            }
            val steps = 12
            // Tighter if it would touch the cape it goes around
            for (attempt in 0 until 6) {
                var isFree = true
                for (i in 0..steps) point(i / steps.toFloat()) { px, pz, dx, dz -> hypot(dx, dz).coerceAtLeast(0.0001f).let { if (i in 2..steps - 2 && !isClear(px, pz, dx / it, dz / it)) isFree = false } }
                if (isFree) break
                cut *= 0.7f
            }
            straight(fromX, fromZ, x + backX / back * cut, z + backZ / back * cut)
            for (i in 0..steps) point(i / steps.toFloat(), ::add)
            fromX = x + aheadX / ahead * cut
            fromZ = z + aheadZ / ahead * cut
        }
        straight(fromX, fromZ, places.last()[0], places.last()[1])
        return line.toFloatArray()
    }

    companion object {
        /** In this order a city looks for the sea to build its harbour, see CityBuilder.harbour */
        val QUAY_SIDES = intArrayOf(5, 3, 4, 0, 2, 1)
        private const val NEAREST = 2
        /** What it may cost at most: some 30 tiles over the open sea */
        private const val LONGEST = 34f
        private const val WELL_OFF = 4
        /** On top of 1 for a tile, by its distance from the shore */
        private val NEAR_SHORE = floatArrayOf(0f, 2.2f, 0.7f, 0.2f, 0f)
        private const val BUSY = 1.5f
        /** On each side of the line */
        private const val ROOM = 0.34f
        /** From where a bend begins to the corner it cuts */
        private const val WIDEST = 3.2f
        private const val SPACING = 0.4f
    }
}
