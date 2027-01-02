package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.atan2
import kotlin.math.hypot

/**
 *  Where three or more roads meet: each arm ends at a mouth, and between the mouths lies one surface, whose corners are rounded by all the wheels that have
 *  cut them. Knows nothing of drawing.
 *  @param strands All roads of a tile, each from one side to another
 *  @param half Of the width of the roads, without their verges
 */
internal class RoadFork(strands: List<Ways.Strand>, private val half: Float) {
    /** One road up to where the others join it: points [first] (at the edge of the tile) to [last] (at the mouth), which may be the lower number */
    class Arm internal constructor(val strand: Ways.Strand, val side: Int, val first: Int, val last: Int) {
        /** Outwards */
        internal val dx = strand.dx(last) * if (first > last) 1f else -1f
        internal val dz = strand.dz(last) * if (first > last) 1f else -1f
        val x get() = strand.x(last)
        val z get() = strand.z(last)
        val y get() = strand.y(last)
    }

    /** A place on the kerb: [nx], [nz] point away from the road. [isMouth]: here an arm goes on, and there is no verge from this one to the next */
    class Kerb internal constructor(val x: Float, val z: Float, val y: Float, val nx: Float, val nz: Float, val isMouth: Boolean)

    val arms: List<Arm>
    val kerbs = ArrayList<Kerb>()
    val x: Float
    val z: Float
    val y: Float

    init {
        val sides = strands.flatMap { listOf(it.from, it.to) }.filter { it >= 0 }.distinct()
        // All of them pass by here
        x = strands.map { it.x(it.size / 2) }.average().toFloat()
        z = strands.map { it.z(it.size / 2) }.average().toFloat()
        y = strands.map { it.y(it.size / 2) }.average().toFloat()
        arms = sides.map { side -> armOf(side, strands.filter { it.from == side || it.to == side }) }.sortedBy { atan2(it.z - z, it.x - x) }
        for ((n, arm) in arms.withIndex()) {
            val next = arms[(n + 1) % arms.size]
            // Seen from the middle, angles grow from +x to +z, so the next arm lies to the right of this one's way outwards
            kerbs.add(Kerb(arm.x + arm.dz * half, arm.z - arm.dx * half, arm.y, arm.dz, -arm.dx, true))
            corner(arm, next)
        }
    }

    private fun armOf(side: Int, strands: List<Ways.Strand>): Arm {
        // The one that bends the least
        val main = strands.maxByOrNull { it.dx(0) * it.dx(it.size - 1) + it.dz(0) * it.dz(it.size - 1) }!!
        fun order(of: Ways.Strand) = if (of.from == side) 0 until of.size else of.size - 1 downTo 0
        val order = order(main).toList()
        var last = order[1]
        for (n in 1 until order.size) {
            val i = order[n]
            if (hypot(main.x(i) - x, main.z(i) - z) < MOUTH) break
            // As far as all that come in here go the same way
            if (strands.any { other -> other !== main && order(other).minOf { hypot(other.x(it) - main.x(i), other.z(it) - main.z(i)) } > APART }) break
            last = i
        }
        return Arm(main, side, order[0], last)
    }

    /** From the right of one arm to the left of the next */
    private fun corner(arm: Arm, next: Arm) {
        val ax = arm.x - arm.dz * half; val az = arm.z + arm.dx * half
        val bx = next.x + next.dz * half; val bz = next.z - next.dx * half
        // Where both kerbs would meet if they went on straight
        val cross = arm.dx * next.dz - arm.dz * next.dx
        var cx = (ax + bx) / 2
        var cz = (az + bz) / 2
        if (kotlin.math.abs(cross) > 0.05f) {
            val s = ((bx - ax) * next.dz - (bz - az) * next.dx) / cross
            val t = ((bx - ax) * arm.dz - (bz - az) * arm.dx) / cross
            if (s < 0f && t < 0f && s > -2 * MOUTH && t > -2 * MOUTH) { cx = ax + arm.dx * s; cz = az + arm.dz * s }
        }
        for (i in 0..STEPS) {
            val t = i / STEPS.toFloat()
            val px = (1 - t) * (1 - t) * ax + 2 * t * (1 - t) * cx + t * t * bx
            val pz = (1 - t) * (1 - t) * az + 2 * t * (1 - t) * cz + t * t * bz
            var dx = (1 - t) * (cx - ax) + t * (bx - cx)
            var dz = (1 - t) * (cz - az) + t * (bz - cz)
            hypot(dx, dz).coerceAtLeast(1e-5f).let { dx /= it; dz /= it }
            val edge = if (t < 0.5f) mix(arm.y, y, 2 * t * 0.8f) else mix(y, next.y, 1 - 2 * (1 - t) * 0.8f)
            kerbs.add(Kerb(px, pz, edge, dz, -dx, false))
        }
    }

    companion object {
        /** From the middle to where the arms end, at most */
        private const val MOUTH = 0.27f
        /** Two roads further apart than this are two */
        private const val APART = 0.014f
        private const val STEPS = 6
    }
}
