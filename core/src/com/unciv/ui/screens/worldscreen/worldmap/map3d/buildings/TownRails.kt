package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import kotlin.math.atan2
import kotlin.math.hypot

/**
 *  What becomes of the railways that come into a town. Two that come in over sides next to each other are one line that runs through it, past a station on the curve.
 *  Any other one ends at the square, with its platform beside it and buffers at its end, as in the great cities of Europe. Within walls all of them do:
 *  a curve that goes through two gates would be too sharp for a train.
 *  @param sides Of the tile, over which they come
 */
internal class TownRails(sides: List<Int>, isWalled: Boolean) {
    /** Two sides each */
    val through = ArrayList<IntArray>()
    /** All other sides */
    val ends: List<Int>

    init {
        // Beginning in front, where a line that runs on is seen best
        if (!isWalled) for (n in 0 until 6) {
            val side = (CityPlan.FRONT + n) % 6
            val next = (side + 1) % 6
            if (side in sides && next in sides && through.none { side in it || next in it }) through.add(intArrayOf(side, next))
        }
        ends = sides.filter { side -> through.none { side in it } }
    }

    fun throughOf(side: Int) = through.firstOrNull { side in it }

    /** Without heights */
    val stations: List<Ways.Station> by lazy {
        through.map { (a, b) ->
            val line = lineOf(a, b)
            val at = line.size / Ways.STRIDE / 2 * Ways.STRIDE
            val away = hypot(line[at], line[at + 1])
            // The track bends around it, and must not touch its ends
            stationBeside(line[at], line[at + 1], line[at + 2], line[at + 3], line[at] / away, line[at + 1] / away, Ways.PLATFORM + BEND_ROOM)
        } + ends.map { side ->
            val dx = NEIGHBOR_X[side] / HexGrid3D.SQRT3
            val dz = NEIGHBOR_Z[side] / HexGrid3D.SQRT3
            // To the side away from the viewer. Beside a track that runs straight to and fro, to the right.
            val way = if (dx < -0.01f) 1f else -1f
            stationBeside(dx * TERMINUS, dz * TERMINUS, dx, dz, -dz * way, dx * way)
        }
    }

    /** Where people cross the line to get from the town to its station: x, z and the direction of the track. Only where it runs through. */
    val crossings: List<FloatArray> by lazy { through.map { (a, b) -> lineOf(a, b).let { line -> (line.size / Ways.STRIDE / 2 * Ways.STRIDE).let { at -> floatArrayOf(line[at], line[at + 1], line[at + 2], line[at + 3]) } } } }

    /** Along a line that runs through, the platform in front of its station: x, z and the direction of the track for each piece of it */
    val platforms: List<FloatArray> by lazy {
        through.flatMap { (a, b) ->
            val line = lineOf(a, b)
            val route = TrackWork.Route(Ways.Strand(0, a, b, true, line))
            route.goTo(route.length / 2)
            // The building is to the right or to the left
            val side = if (-route.dz * route.x + route.dx * route.z > 0f) 1f else -1f
            List(PLATFORM_PIECES) { n ->
                route.goTo(route.length / 2 + (n - (PLATFORM_PIECES - 1) / 2f) * PLATFORM_PIECE, side * PLATFORM_MIDDLE)
                floatArrayOf(route.x, route.z, route.dx * side, route.dz * side)
            }
        }
    }

    companion object {
        private const val BEND_ROOM = 0.042f
        private const val PLATFORM_PIECES = 5
        private const val PLATFORM_PIECE = 0.082f
        /** From the track to the middle of a platform that is laid along it */
        private const val PLATFORM_MIDDLE = 0.072f
        /** Of a station at the end of a line, along its track */
        private const val TERMINUS = 0.70f

        /** From the middle of one edge to that of the next, as points of a [Ways.Strand] without heights */
        fun lineOf(from: Int, to: Int): FloatArray = lines.getOrPut(from * 6 + to) { Easing({ _, _ -> 0 }, { listOf(from, to) }, { _, _ -> true }).points(0, from, to) }.copyOf()
        private val lines = java.util.concurrent.ConcurrentHashMap<Int, FloatArray>()

        private fun stationBeside(x: Float, z: Float, dx: Float, dz: Float, awayX: Float, awayZ: Float, distance: Float = Ways.PLATFORM): Ways.Station {
            // Its front with the entrance looks away from the track
            val way = if (-dz * awayX + dx * awayZ > 0f) 1f else -1f
            return Ways.Station(x + awayX * distance, z + awayZ * distance, 0f, atan2(-dz * way, dx * way), awayX, awayZ)
        }
    }
}
