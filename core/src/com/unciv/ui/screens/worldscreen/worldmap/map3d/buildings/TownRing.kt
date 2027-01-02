package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.lengthOf
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.max

/**
 *  The walls of a town and the gates in them, as its plan has them. All who lay or plant something near a town ask it, on its own tile and on those around it,
 *  so that nothing comes under a wall. Coordinates are relative to the town's tile.
 *  @param corners x and z of each, all the way around. The main gate lies between the last and the first.
 */
internal class TownRing(val corners: List<FloatArray>, val gates: List<Gate>) {
    /**
     *  @param stretch Number of the corner before it
     *  @param share Where between that and the next one, 0 to 1
     *  @param dx,dz Outwards, across the wall
     *  @param side Of the tile, if a road comes in over that, or -1
     */
    class Gate(val stretch: Int, val share: Float, val x: Float, val z: Float, val dx: Float, val dz: Float, val side: Int, val isMain: Boolean)

    private val size = corners.size
    /** Of each stretch: outwards, and how far it is from the middle in that direction */
    private val normals = FloatArray(size * 3).also {
        for (i in 0 until size) {
            val a = corners[i]
            val b = corners[(i + 1) % size]
            val length = lengthOf(b[0] - a[0], b[1] - a[1]).coerceAtLeast(1e-5f)
            var x = (b[1] - a[1]) / length
            var z = -(b[0] - a[0]) / length
            if (x * a[0] + z * a[1] < 0f) { x = -x; z = -z }
            it[i * 3] = x
            it[i * 3 + 1] = z
            it[i * 3 + 2] = x * a[0] + z * a[1]
        }
    }

    /** How far outside of the line of the walls a place is, negative inside. It is what it says beside a wall, and less than that beyond a corner. */
    fun outside(x: Float, z: Float): Float {
        var most = -1f
        for (i in 0 until size) most = max(most, normals[i * 3] * x + normals[i * 3 + 1] * z - normals[i * 3 + 2])
        return most
    }

    /** A place before a stretch of the wall, by the share of its length */
    fun along(stretch: Int, share: Float, away: Float): FloatArray {
        val a = corners[stretch]
        val b = corners[(stretch + 1) % size]
        return floatArrayOf(mix(a[0], b[0], share) + normals[stretch * 3] * away, mix(a[1], b[1], share) + normals[stretch * 3 + 1] * away)
    }

    /** The gate through which the road from one side of the tile comes in */
    fun gateOf(side: Int) = gates.firstOrNull { it.side == side }

    /** The nearest place outside of the walls that is as far from them as [away], from a place further out */
    fun before(x: Float, z: Float, away: Float): FloatArray {
        var i = 0
        for (k in 0 until size) if (normals[k * 3] * x + normals[k * 3 + 1] * z - normals[k * 3 + 2] > normals[i * 3] * x + normals[i * 3 + 1] * z - normals[i * 3 + 2]) i = k
        val out = normals[i * 3] * x + normals[i * 3 + 1] * z - normals[i * 3 + 2] - away
        return floatArrayOf(x - normals[i * 3] * out, z - normals[i * 3 + 1] * out)
    }

    /**
     *  What is left of a field, given by its corners in turn, outside of the walls: cut along the wall that it comes closest to from outside.
     *  @param margin To stay away from the wall
     *  @return the same if it is clear of them, null if nothing is left that is worth it
     */
    fun cut(x: FloatArray, z: FloatArray, margin: Float): Pair<FloatArray, FloatArray>? {
        // The stretch that most of it lies outside of
        var best = -1
        var most = -Float.MAX_VALUE
        for (i in 0 until size) {
            val least = x.indices.minOf { normals[i * 3] * x[it] + normals[i * 3 + 1] * z[it] } - normals[i * 3 + 2]
            if (least > most) { most = least; best = i }
        }
        if (most >= margin) return x to z
        fun out(k: Int) = normals[best * 3] * x[k] + normals[best * 3 + 1] * z[k] - normals[best * 3 + 2] - margin
        val count = x.size
        val newX = x.copyOf()
        val newZ = z.copyOf()
        // Each corner that is too near moves along the side that leads away from the wall
        for (k in 0 until count) {
            val here = out(k)
            if (here >= 0f) continue
            val next = (k + 1) % count
            val last = (k + count - 1) % count
            val away = if (out(next) > out(last)) next else last
            val there = out(away)
            if (there <= 0f) return null
            val t = -here / (there - here)
            newX[k] = mix(x[k], x[away], t)
            newZ[k] = mix(z[k], z[away], t)
        }
        return newX to newZ
    }
}
