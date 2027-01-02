package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/**
 *  Where a town meets the sea, a lake or a river. All around it the distance to its edge and to the water are measured; where the two come close, a quay or a wall follows the
 *  shore as it really runs, and the ground between is filled up to it. Knows nothing of drawing. Places are relative to the middle of the town's tile.
 */
internal class Waterfront(private val town: (angle: Float) -> Float, private val water: (x: Float, z: Float) -> Water, private val isCrossed: (x: Float, z: Float) -> Boolean, harbours: List<Float>,
                          /** Without walls nothing says how far its streets go: then there is a promenade of the same width everywhere */
                          private val isOpen: Boolean = false) {
    enum class Water { None, Sea, River }

    /** One stretch of shore. [points]: x, z, outwards as x and z, and how far inside the edge of the town is: five numbers for each, [PITCH] apart
     *  @param isHarbour Where ships are moored; elsewhere the wall only keeps the water out */
    class Quay(val points: FloatArray, val isRiver: Boolean, val isHarbour: BooleanArray) {
        val size get() = points.size / STRIDE
        val level get() = if (isRiver) RIVER_LEVEL else SEA_LEVEL
        fun x(i: Int) = points[i * STRIDE]
        fun z(i: Int) = points[i * STRIDE + 1]
        fun outX(i: Int) = points[i * STRIDE + 2]
        fun outZ(i: Int) = points[i * STRIDE + 3]
        fun depth(i: Int) = points[i * STRIDE + 4]
    }

    val quays: List<Quay>

    init {
        val edge = FloatArray(RAYS)
        val kinds = Array(RAYS) { Water.None }
        val reach = FloatArray(RAYS)
        val isPort = BooleanArray(RAYS)
        for (i in 0 until RAYS) {
            val angle = angleOf(i)
            edge[i] = town(angle)
            isPort[i] = harbours.any { apart(angle, it) < PORT }
            var at = max(0.30f, edge[i] - 0.10f)
            val end = min(FARTHEST, edge[i] + if (isPort[i]) HARBOUR_REACH else RIVER_REACH)
            while (at < end) {
                val found = water(cos(angle) * at, sin(angle) * at)
                if (found == Water.Sea && !isPort[i] && at > edge[i] + REACH) break
                // A town without walls leaves the bank of its river as it is
                if (found == Water.River && isOpen) break
                if (found != Water.None) { kinds[i] = found; break }
                at += 0.01f
            }
            // Room to walk along the walls, also where they stood in the surf
            reach[i] = max(at + SHORE, edge[i] + WALK)
            if (kinds[i] != Water.None && isCrossed(cos(angle) * reach[i], sin(angle) * reach[i])) kinds[i] = Water.None
        }
        // Small bays of dry land between two stretches of the same water are filled up
        for (i in 0 until RAYS) if (kinds[i] == Water.None && !isCrossed(cos(angleOf(i)) * (edge[i] + WALK), sin(angleOf(i)) * (edge[i] + WALK))) {
            val before = (1..GAP).firstOrNull { kinds[(i - it).mod(RAYS)] != Water.None }
            val after = (1..GAP).firstOrNull { kinds[(i + it) % RAYS] != Water.None }
            if (before == null || after == null || before + after > GAP + 1) continue
            kinds[i] = kinds[(i - before).mod(RAYS)]
            reach[i] = max(edge[i] + WALK, mix(reach[(i - before).mod(RAYS)], reach[(i + after) % RAYS], before / (before + after).toFloat()))
        }
        quays = arcs(kinds).mapNotNull { quay(it, kinds, reach, edge, isPort) }
    }

    /** Runs of neighbouring rays with the same water, in order */
    private fun arcs(kinds: Array<Water>): List<IntArray> {
        val start = (0 until RAYS).firstOrNull { kinds[it] != kinds[(it + RAYS - 1) % RAYS] }
            // Water all around
            ?: return if (kinds[0] == Water.None) emptyList() else listOf(IntArray(RAYS + 1) { it % RAYS })
        val found = ArrayList<IntArray>()
        var run = ArrayList<Int>()
        for (n in 0..RAYS) {
            val i = (start + n) % RAYS
            if (run.isNotEmpty() && (n == RAYS || kinds[i] != kinds[run.last()])) { found.add(run.toIntArray()); run = ArrayList() }
            if (n < RAYS && kinds[i] != Water.None) run.add(i)
        }
        return found
    }

    private fun quay(rays: IntArray, kinds: Array<Water>, reach: FloatArray, edge: FloatArray, isPort: BooleanArray): Quay? {
        if (rays.size < 4) return null
        // No mason follows every stone of a shore
        var out = FloatArray(rays.size) { reach[rays[it]] }
        for (round in 0 until SMOOTHING) out = FloatArray(out.size) { i ->
            val mean = (out[max(0, i - 1)] + 2 * out[i] + out[min(out.size - 1, i + 1)]) / 4
            max(mean, edge[rays[i]] + WALK)
        }
        val line = List(out.size) { floatArrayOf(cos(angleOf(rays[it])) * out[it], sin(angleOf(rays[it])) * out[it], (if (isPort[rays[it]]) 1f else 0f), out[it] - edge[rays[it]]) }
        val lengths = FloatArray(line.size)
        for (i in 1 until line.size) lengths[i] = lengths[i - 1] + hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1])
        val whole = lengths.last()
        if (whole < (if (isOpen && rays.none { isPort[it] }) 2 else 1) * LEAST) return null
        val count = (whole / PITCH).roundToInt().coerceAtLeast(2)
        val points = FloatArray((count + 1) * STRIDE)
        val ports = BooleanArray(count + 1)
        var k = 1
        for (n in 0..count) {
            val at = whole * n / count
            while (k < line.size - 1 && lengths[k] < at) k++
            val t = ((at - lengths[k - 1]) / (lengths[k] - lengths[k - 1]).coerceAtLeast(1e-5f)).coerceIn(0f, 1f)
            for (c in 0..1) points[n * STRIDE + c] = mix(line[k - 1][c], line[k][c], t)
            // Narrow where it begins, or its paving would lie on the beach like a board
            val taper = min(n, count - n) * PITCH
            points[n * STRIDE + 4] = if (isOpen) min(PROMENADE, 0.03f + 0.5f * taper) else min(mix(line[k - 1][3], line[k][3], t), 0.06f + 0.9f * taper)
            ports[n] = mix(line[k - 1][2], line[k][2], t) > 0.5f
        }
        for (n in 0..count) {
            val a = max(0, n - 1) * STRIDE
            val b = min(count, n + 1) * STRIDE
            val dx = points[b] - points[a]
            val dz = points[b + 1] - points[a + 1]
            val length = hypot(dx, dz).coerceAtLeast(1e-5f)
            // The rays go around from x towards z, so outwards is on this side
            points[n * STRIDE + 2] = dz / length
            points[n * STRIDE + 3] = -dx / length
        }
        return Quay(points, kinds[rays[0]] == Water.River, ports)
    }

    /** Height of the paved ground at a place, or no number where there is none */
    fun heightAt(x: Float, z: Float): Float {
        for (quay in quays) for (i in 1 until quay.size) {
            val ax = quay.x(i - 1); val az = quay.z(i - 1)
            val dx = quay.x(i) - ax; val dz = quay.z(i) - az
            val t = ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)
            // Behind a bend inwards there is a wedge between two stretches
            if (t < -0.35f || t > 1.35f || i == 1 && t < 0f || i == quay.size - 1 && t > 1f) continue
            val inside = -((x - ax) * quay.outX(i) + (z - az) * quay.outZ(i))
            if (inside > -0.005f && inside < mix(quay.depth(i - 1), quay.depth(i), t.coerceIn(0f, 1f))) return quay.level
        }
        return Float.NaN
    }

    companion object {
        const val STRIDE = 5
        /** Of the pieces in tools/ways3d/coast.py */
        const val PITCH = 0.10f
        const val SEA_LEVEL = 0.060f
        const val RIVER_LEVEL = 0.085f
        private const val RAYS = 120
        /** As far from a town the water is still none of its business */
        private const val REACH = 0.17f
        private const val RIVER_REACH = 0.30f
        private const val HARBOUR_REACH = 0.42f
        private const val FARTHEST = 1.22f
        /** Half the angle that ships are moored in */
        private const val PORT = 0.72f
        /** From the water's edge, and least from the walls */
        private const val SHORE = 0.020f
        private const val WALK = 0.115f
        private const val PROMENADE = 0.115f
        private const val GAP = 5
        private const val SMOOTHING = 14
        private const val LEAST = 0.22f

        private fun angleOf(ray: Int) = ray * 2 * PI.toFloat() / RAYS
        fun apart(a: Float, b: Float) = abs(atan2(sin(a - b), cos(a - b)))
    }
}
