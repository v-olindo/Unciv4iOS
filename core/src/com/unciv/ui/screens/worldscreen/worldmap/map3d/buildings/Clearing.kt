package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min

/**
 *  The one place to ask, on a tile, where nothing may grow, be ploughed or be built: under walls and close before them, on roads and railways.
 *  Whoever scatters, sows or builds asks here, whichever tile the town or the road is on. Coordinates are relative to the middle of the tile.
 */
internal class Clearing {
    private class Walls(val ring: TownRing, val x: Float, val z: Float)
    private val walls = ArrayList<Walls>()
    /** Five numbers for each piece of way: both ends, and half of its width */
    private val ways = ArrayList<FloatArray>()
    val isEmpty get() = walls.isEmpty() && ways.isEmpty()

    /** @param x,z From the middle of this tile to that of the town */
    fun add(ring: TownRing, x: Float, z: Float) { walls.add(Walls(ring, x, z)) }

    /** @param x,z From the middle of this tile to that of the tile of the way */
    fun add(strand: Ways.Strand, x: Float, z: Float) {
        val half = if (strand.isRail) RAIL else ROAD
        // Every fourth point will do
        var i = 0
        while (i < strand.size - 1) {
            val next = min(strand.size - 1, i + 4)
            if (!(strand.isInTunnel(i) && strand.isInTunnel(next)) && hypot(strand.x(i) + x, strand.z(i) + z) < REACH) ways.add(floatArrayOf(strand.x(i) + x, strand.z(i) + z, strand.x(next) + x, strand.z(next) + z, half))
            i = next
        }
    }

    /** Room for somebody who stands at the end of a way, at a station for instance */
    fun add(x: Float, z: Float, radius: Float) { ways.add(floatArrayOf(x, z, x, z, radius)) }

    /** How far outside of the nearest walls a place is */
    fun fromWalls(x: Float, z: Float): Float {
        var least = Float.MAX_VALUE
        for (i in walls.indices) walls[i].let { least = min(least, it.ring.outside(x - it.x, z - it.z)) }
        return least
    }

    /** How far beside the nearest way a place is: 0 at the end of its verge */
    fun fromWays(x: Float, z: Float): Float {
        var least = Float.MAX_VALUE
        for (i in ways.indices) {
            val way = ways[i]
            val dx = way[2] - way[0]
            val dz = way[3] - way[1]
            val t = (((x - way[0]) * dx + (z - way[1]) * dz) / max(1e-6f, dx * dx + dz * dz)).coerceIn(0f, 1f)
            least = min(least, hypot(x - way[0] - dx * t, z - way[1] - dz * t) - way[4])
        }
        return least
    }

    /** Whether something wild, or a house, has room there. @param room How far it reaches from its middle */
    fun isClear(x: Float, z: Float, room: Float) = (walls.isEmpty() || fromWalls(x, z) > WALL + room) && (ways.isEmpty() || fromWays(x, z) > room)

    /** The same for what people keep closer to the walls: fields and fences */
    fun isClearOfWalls(x: Float, z: Float, room: Float = 0f) = walls.isEmpty() || fromWalls(x, z) > FIELD + room

    fun isClear(box: CityPlan.Box): Boolean {
        if (isEmpty) return true
        for (a in -1..1) for (b in -1..1) {
            val u = a * box.halfWidth
            val v = b * box.halfDepth
            val x = box.x + u * kotlin.math.cos(box.turn) + v * kotlin.math.sin(box.turn)
            val z = box.z - u * kotlin.math.sin(box.turn) + v * kotlin.math.cos(box.turn)
            if (!isClearOfWalls(x, z) || fromWays(x, z) < 0f) return false
        }
        return true
    }

    /**
     *  What is left of a field: cut off along walls and ways, so that it ends in line with them.
     *  @param plot In world coordinates; [originX], [originZ]: the middle of this tile there
     *  @return null if not enough is left to be worth a plough
     */
    fun fit(plot: Countryside.Plot, originX: Float, originZ: Float): Countryside.Plot? {
        if (isEmpty) return plot
        var x = FloatArray(4) { plot.x[it] - originX }
        var z = FloatArray(4) { plot.z[it] - originZ }
        val whole = areaOf(x, z)
        for (wall in walls) {
            val cut = wall.ring.cut(FloatArray(4) { x[it] - wall.x }, FloatArray(4) { z[it] - wall.z }, FIELD) ?: return null
            x = FloatArray(4) { cut.first[it] + wall.x }
            z = FloatArray(4) { cut.second[it] + wall.z }
        }
        for (way in ways) {
            val length = hypot(way[2] - way[0], way[3] - way[1])
            if (!isNear(way, x, z)) continue
            if (length < 1e-4f) {
                // A round place: along the line that touches it on the side of the field
                val offX = (x[0] + x[1] + x[2] + x[3]) / 4 - way[0]
                val offZ = (z[0] + z[1] + z[2] + z[3]) / 4 - way[1]
                val off = hypot(offX, offZ)
                if (off < 1e-3f || !cut(x, z, offX / off, offZ / off, (offX * way[0] + offZ * way[1]) / off + way[4] + VERGE)) return null
                continue
            }
            var nx = -(way[3] - way[1]) / length
            var nz = (way[2] - way[0]) / length
            // On the side where most of it is
            val middle = ((x[0] + x[1] + x[2] + x[3]) / 4 - way[0]) * nx + ((z[0] + z[1] + z[2] + z[3]) / 4 - way[1]) * nz
            if (middle < 0f) { nx = -nx; nz = -nz }
            if (!cut(x, z, nx, nz, nx * way[0] + nz * way[1] + way[4] + VERGE)) return null
        }
        val left = areaOf(x, z)
        if (left < LEAST * whole || left < SMALLEST || narrowest(x, z) < NARROWEST) return null
        if (left == whole) return plot
        return Countryside.Plot(plot.column, plot.row, FloatArray(4) { x[it] + originX }, FloatArray(4) { z[it] + originZ }, plot.block)
    }

    private fun isNear(way: FloatArray, x: FloatArray, z: FloatArray): Boolean {
        for (n in 0..8) {
            val px = mix(way[0], way[2], n / 8f)
            val pz = mix(way[1], way[3], n / 8f)
            var out = -Float.MAX_VALUE
            for (i in 0 until 4) {
                val k = (i + 1) % 4
                val length = hypot(x[k] - x[i], z[k] - z[i]).coerceAtLeast(1e-5f)
                // Corners go around one way, so outside is always on the same hand
                out = max(out, ((px - x[i]) * (z[k] - z[i]) - (pz - z[i]) * (x[k] - x[i])) / length)
            }
            if (out < way[4] + VERGE) return true
        }
        return false
    }

    /** Moves corners that lie short of a line along the side that leads beyond it */
    private fun cut(x: FloatArray, z: FloatArray, nx: Float, nz: Float, from: Float): Boolean {
        val out = FloatArray(4) { x[it] * nx + z[it] * nz - from }
        val oldX = x.copyOf()
        val oldZ = z.copyOf()
        for (k in 0 until 4) {
            if (out[k] >= 0f) continue
            val next = (k + 1) % 4
            val last = (k + 3) % 4
            val away = if (out[next] > out[last]) next else last
            if (out[away] <= 0f) return false
            val t = -out[k] / (out[away] - out[k])
            x[k] = mix(oldX[k], oldX[away], t)
            z[k] = mix(oldZ[k], oldZ[away], t)
        }
        return true
    }

    private fun areaOf(x: FloatArray, z: FloatArray) = abs((0 until 4).sumOf { i -> (x[i] * z[(i + 1) % 4] - x[(i + 1) % 4] * z[i]).toDouble() }.toFloat()) / 2
    private fun narrowest(x: FloatArray, z: FloatArray) = min(
        max(hypot(x[1] - x[0], z[1] - z[0]), hypot(x[2] - x[3], z[2] - z[3])), max(hypot(x[3] - x[0], z[3] - z[0]), hypot(x[2] - x[1], z[2] - z[1])))

    companion object {
        /** From the line of a wall to what grows before it: its bank, a berm, and ground that is kept open for those who stand on it */
        const val WALL = 0.13f
        /** The same for a field */
        const val FIELD = 0.12f
        /** Half the width of ways with their verges */
        private const val ROAD = 0.105f
        private const val RAIL = 0.085f
        /** Between a road and a field */
        private const val VERGE = 0.02f
        /** What lies further from the middle of the tile is of no interest to it */
        private const val REACH = 1.7f
        /** Of a field: as a share of what it was, in size, and in width */
        private const val LEAST = 0.22f
        private const val SMALLEST = 0.030f
        private const val NARROWEST = 0.13f
    }
}
