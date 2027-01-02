package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 *  Curves of railways: as wide as there is room for, easing in and out as real ones do, so that nobody is thrown against the window. Knows nothing of heights or drawing.
 *
 *  Between two sides next to each other a tile has room for a radius of 8 gauges only. So a curve begins on the tile before and ends on the one behind it: the track crosses
 *  the edge in its middle as ever, where bridges and gates are, but slanting. Both tiles find the same [lean]. Two that turn the same way need none, and between bends
 *  to different sides there is the more of it.
 *
 *  @param isFixed Where a railway has to go straight across an edge, as to a bridge or a town
 *  @param slant In and beside hills, where the land says how a line runs: how the way from where it passes on a tile to the middle of an edge lies to straight across.
 *  Then it goes over the edge in the mean direction of both tiles. Null where that is for the curves alone to say.
 */
internal class Easing(private val beside: (tile: Int, side: Int) -> Int, private val sidesOf: (tile: Int) -> List<Int>, private val slant: (tile: Int, side: Int) -> Float? = { _, _ -> null }, private val isFixed: (tile: Int, side: Int) -> Boolean) {

    /** From straight across, in radians, from x towards z if it is more than 0, looking out of [tile] */
    fun lean(tile: Int, side: Int): Float {
        if (isFixed(tile, side)) return 0f
        val there = beside(tile, side)
        val back = (side + 3) % 6
        val own = slant(tile, side)
        // Where a third line joins in the hills there is no room for all of them to slant
        if (own != null) return if (sidesOf(tile).size > 2 || sidesOf(there).size > 2) 0f else ((own + slant(there, back)!!) / 2).coerceIn(-MOST, MOST)
        return if (isSameWay(sidesOf(tile), side, sidesOf(there), back)) 0f else (wish(tile, side) + wish(there, back)).coerceIn(-MOST, MOST)
    }

    fun isOneLine(tile: Int, side: Int) = !isFixed(tile, side) && sidesOf(tile).size == 2 && sidesOf(beside(tile, side)).size == 2

    /** Whether what goes over an edge is bent to the same side before and behind it */
    private fun isSameWay(sides: List<Int>, side: Int, beyond: List<Int>, back: Int) =
        sides.sumOf { (if (it == side) 0f else simpleWish(it, side)).toDouble() } * beyond.sumOf { (if (it == back) 0f else simpleWish(it, back)).toDouble() } < -1e-6

    /** What the tracks on one tile would like best for the edge they leave it over. At a junction they have to agree. */
    private fun wish(tile: Int, side: Int): Float {
        val sides = sidesOf(tile)
        if (sides.size < 2) return 0f
        var sum = 0f
        for (from in sides) if (from != side && canLean(tile, from, side) && (sides.size == 2 || sides.sumOf { (if (it == from) 0f else simpleWish(it, from)).toDouble() } * simpleWish(side, from) > 1e-3)) sum += simpleWish(from, side)
        return sum / (sides.size - 1)
    }

    /** It helps only if the other end of the curve can do it too: else that would be bent the more */
    private fun canLean(tile: Int, from: Int, side: Int) = !isFixed(tile, from) && !isSameWay(listOf(side, from), from, sidesOf(beside(tile, from)), (from + 3) % 6)

    /** How strongly the way from one side to another is bent where it leaves the tile, if it slants by [lean] there */
    private fun bend(tile: Int, from: Int, side: Int, lean: Float): Float {
        val own = bend(from, side, lean)
        // Two that go on as one line are bent the same
        if (isFixed(tile, side) || sidesOf(tile).size != 2 || slant(tile, side) != null) return own
        val there = beside(tile, side)
        val back = (side + 3) % 6
        val next = sidesOf(there).takeIf { it.size == 2 }?.firstOrNull { it != back } ?: return own
        // Seen from the other side a line slants the same way, but is bent the other way
        val other = -bend(next, back, lean)
        return if (own == 0f || other == 0f) own + other else if (own * other < 0f) 0f else (own + other) / 2
    }

    /** From the middle of one edge to that of another. On a bridge it is straight, and the curve begins behind it. */
    fun points(tile: Int, from: Int, to: Int, isFromBridge: Boolean = false, isToBridge: Boolean = false): FloatArray {
        val leanFrom = lean(tile, from)
        val leanTo = lean(tile, to)
        return curve(from, to, leanFrom, leanTo, bend(tile, to, from, leanFrom), bend(tile, from, to, leanTo), isFromBridge, isToBridge)
    }

    /** One that ends on the tile, [end] from its middle, heading straight for that */
    fun stub(tile: Int, side: Int, end: Float): FloatArray {
        val lean = lean(tile, side)
        val next = sidesOf(beside(tile, side)).takeIf { it.size == 2 }?.firstOrNull { it != (side + 3) % 6 }
        val points = curve(side, side, 0f, lean, 0f, if (isFixed(tile, side) || next == null || slant(tile, side) != null) 0f else -bend(next, (side + 3) % 6, lean), isFromBridge = false, isToBridge = false, start = end)
        return points
    }

    companion object {
        /** In radians */
        private const val MOST = 0.55f
        private const val STEPS = 16
        private const val STRAIGHT = 4
        private const val PACES = 13

        /** On a tile whose neighbours go on straight */
        fun alone(sides: List<Int>) = Easing({ _, side -> side + 1 }, { if (it == 0) sides else emptyList() }) { _, _ -> false }

        /** 1 if the way from one side to another turns from x towards z, which is to the right, as z is to the viewer */
        private fun way(from: Int, to: Int) = if ((to - from).mod(6) < 3) 1f else -1f
        private fun apart(from: Int, to: Int) = (to - from).mod(6).let { min(it, 6 - it) }

        /** The best for a single curve between straight tracks, found by trying all. What of its turn is not done yet at the edge is done on the next tile. */
        private fun simpleWish(from: Int, side: Int) = when (apart(from, side)) { 1 -> -0.50f; 2 -> -0.18f; else -> 0f } * way(from, side)

        private fun bend(from: Int, side: Int, lean: Float): Float {
            val way = way(from, side)
            val helps = -way * lean
            return way * when (apart(from, side)) { 1 -> 2.0f - 1.6f * helps; 2 -> 0.67f - 1.0f * helps; else -> 0f }
        }

        /** Of all lines of the fifth degree with these ends the one that is bent least, as points of a [Ways.Strand] without heights. Angles and bends looking outwards. */
        private fun curve(from: Int, to: Int, leanFrom: Float, leanTo: Float, bendFrom: Float, bendTo: Float, isFromBridge: Boolean, isToBridge: Boolean,
            /** If it begins not at the edge but on the way from the middle to it, this far out */
            start: Float = -1f): FloatArray {
            val ends = FloatArray(12)
            val place = FloatArray(6)
            for ((n, side) in intArrayOf(from, to).withIndex()) {
                val lean = if (n == 0) leanFrom else leanTo
                val bend = if (n == 0) bendFrom else bendTo
                val x = NEIGHBOR_X[side] / HexGrid3D.SQRT3
                val z = NEIGHBOR_Z[side] / HexGrid3D.SQRT3
                // Into the tile at the first, out of it at the last
                val way = if (n == 0 && start < 0f) -1f else 1f
                val dx = (x * cos(lean) - z * sin(lean)) * way
                val dz = (x * sin(lean) + z * cos(lean)) * way
                val reach = if (n == 0 && start >= 0f) start else HexGrid3D.HALF_ROW - if (if (n == 0) isFromBridge else isToBridge) Ways.BRIDGE else 0f
                ends[n * 6] = x * reach; ends[n * 6 + 1] = z * reach
                ends[n * 6 + 2] = dx; ends[n * 6 + 3] = dz
                ends[n * 6 + 4] = -dz * bend * way; ends[n * 6 + 5] = dx * bend * way
            }
            val (first, last) = paces(ends, place)
            val points = FloatArray((STEPS + 1) * Ways.STRIDE)
            fun put(i: Int, x: Float, z: Float, dx: Float, dz: Float) {
                val at = i * Ways.STRIDE
                val length = hypot(dx, dz).coerceAtLeast(1e-4f)
                points[at] = x; points[at + 1] = z; points[at + 2] = dx / length; points[at + 3] = dz / length
            }
            val before = if (isFromBridge) STRAIGHT else 0
            val after = if (isToBridge) STRAIGHT else 0
            for (i in 0 until before) mix(HexGrid3D.HALF_ROW, HexGrid3D.HALF_ROW - Ways.BRIDGE, i / before.toFloat()).let { put(i, -ends[2] * it, -ends[3] * it, ends[2], ends[3]) }
            for (i in 0 until after) mix(HexGrid3D.HALF_ROW, HexGrid3D.HALF_ROW - Ways.BRIDGE, i / after.toFloat()).let { put(STEPS - i, ends[8] * it, ends[9] * it, ends[8], ends[9]) }
            for (i in before..STEPS - after) {
                follow(ends, first, last, (i - before) / (STEPS - before - after).toFloat(), place)
                put(i, place[0], place[1], place[2], place[3])
            }
            return points
        }

        /** The same between any two places. [ends]: x, z, the direction and how it is bent there, for the first and the last. */
        fun between(ends: FloatArray, steps: Int): FloatArray {
            val place = FloatArray(6)
            val (first, last) = paces(ends, place, hypot(ends[6] - ends[0], ends[7] - ends[1]).coerceAtMost(1f))
            val points = FloatArray((steps + 1) * Ways.STRIDE)
            for (i in 0..steps) {
                follow(ends, first, last, i / steps.toFloat(), place)
                val length = hypot(place[2], place[3]).coerceAtLeast(1e-4f)
                for (k in 0..1) { points[i * Ways.STRIDE + k] = place[k]; points[i * Ways.STRIDE + 2 + k] = place[2 + k] / length }
            }
            return points
        }

        /** How fast to run through its ends for the curve that is bent least. @param size Of the whole, if it is smaller than a tile: else it would make a loop */
        private fun paces(ends: FloatArray, place: FloatArray, size: Float = 1f): Pair<Float, Float> {
            var first = 1f
            var last = 1f
            var least = Float.MAX_VALUE
            for (n in 0 until PACES * PACES) {
                val a = (0.4f + n / PACES * 0.2f) * size
                val b = (0.4f + n % PACES * 0.2f) * size
                var most = 0f
                for (i in 0..STEPS) {
                    follow(ends, a, b, i / STEPS.toFloat(), place)
                    val speed = hypot(place[2], place[3])
                    most = max(most, abs(place[2] * place[5] - place[3] * place[4]) / max(1e-4f, speed * speed * speed))
                    if (most >= least) break
                }
                // Of those that are as good, the more even one
                if (most < least - 0.001f) { least = most; first = a; last = b }
            }
            return first to last
        }

        /** Place, first and second derivative of the curve of the fifth degree with these ends. [first], [last]: how fast it is run through there */
        private fun follow(ends: FloatArray, first: Float, last: Float, t: Float, place: FloatArray) {
            val t2 = t * t; val t3 = t2 * t; val t4 = t3 * t; val t5 = t4 * t
            for (k in 0..1) {
                val a = ends[k]; val b = ends[6 + k]
                val va = ends[2 + k] * first; val vb = ends[8 + k] * last
                val ca = ends[4 + k] * first * first; val cb = ends[10 + k] * last * last
                place[k] = (1 - 10 * t3 + 15 * t4 - 6 * t5) * a + (t - 6 * t3 + 8 * t4 - 3 * t5) * va + (t2 / 2 - 1.5f * t3 + 1.5f * t4 - t5 / 2) * ca +
                    (t3 / 2 - t4 + t5 / 2) * cb + (-4 * t3 + 7 * t4 - 3 * t5) * vb + (10 * t3 - 15 * t4 + 6 * t5) * b
                place[2 + k] = (-30 * t2 + 60 * t3 - 30 * t4) * a + (1 - 18 * t2 + 32 * t3 - 15 * t4) * va + (t - 4.5f * t2 + 6 * t3 - 2.5f * t4) * ca +
                    (1.5f * t2 - 4 * t3 + 2.5f * t4) * cb + (-12 * t2 + 28 * t3 - 15 * t4) * vb + (30 * t2 - 60 * t3 + 30 * t4) * b
                place[4 + k] = (-60 * t + 180 * t2 - 120 * t3) * a + (-36 * t + 96 * t2 - 60 * t3) * va + (1 - 9 * t + 18 * t2 - 10 * t3) * ca +
                    (3 * t - 12 * t2 + 10 * t3) * cb + (-24 * t + 84 * t2 - 60 * t3) * vb + (60 * t - 180 * t2 + 120 * t3) * b
            }
        }
    }
}
