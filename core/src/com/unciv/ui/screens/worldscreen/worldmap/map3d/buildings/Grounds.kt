package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.round
import kotlin.math.sin

/**
 *  The ground of something that stands alone on a tile, such as a wonder: a circle on which it has laid out everything itself, and the place where people come in, both
 *  relative to the middle of the tile. Nothing grows there, nobody sows there, and roads go around it to its door. Railways keep their course, so where one may pass
 *  [radius] should be no more than 0.42, else 0.60.
 *  See [TileDecorator.groundOf][com.unciv.ui.screens.worldscreen.worldmap.map3d.TileDecorator.groundOf].
 */
internal class Ground(val x: Float, val z: Float, val radius: Float, val doorX: Float, val doorZ: Float) {
    /** From its middle to the door */
    private val doorAngle = atan2(doorZ - z, doorX - x)
    private val ring = radius + BESIDE

    /** Where all roads meet, before the door */
    val meetingX = x + cos(doorAngle) * ring
    val meetingZ = z + sin(doorAngle) * ring

    /** A road from the middle of an edge to the door, as points of a [Ways.Strand] without heights: straight to it if that is in front of it, else around the ground by the shorter way */
    fun road(side: Int): FloatArray {
        val edgeX = NEIGHBOR_X[side] / 2
        val edgeZ = NEIGHBOR_Z[side] / 2
        val inX = -NEIGHBOR_X[side] / HexGrid3D.SQRT3
        val inZ = -NEIGHBOR_Z[side] / HexGrid3D.SQRT3
        var turn = doorAngle - atan2(edgeZ - z, edgeX - x)
        turn -= 2 * PI.toFloat() * round(turn / (2 * PI.toFloat()))
        if (abs(turn) < STRAIGHT_IN) return Easing.between(floatArrayOf(edgeX, edgeZ, inX, inZ, 0f, 0f, meetingX, meetingZ, -cos(doorAngle), -sin(doorAngle), 0f, 0f), STEPS)
        // First a curve that leads onto the circle, as soon as it can without cutting a corner of the ground, then along that
        val way = if (turn > 0f) 1f else -1f
        var reached = 0f
        var onto = 0f
        var first = FloatArray(0)
        var most = -1f
        for (reach in REACHES) {
            if (reach > abs(turn) + 0.2f && first.isNotEmpty()) continue
            val angle = doorAngle - turn + way * minOf(abs(turn), reach)
            val curve = Easing.between(floatArrayOf(edgeX, edgeZ, inX, inZ, 0f, 0f, x + cos(angle) * ring, z + sin(angle) * ring, -sin(angle) * way, cos(angle) * way, -cos(angle) / ring, -sin(angle) / ring), STEPS)
            val room = (0..STEPS).minOf { distance(curve[it * Ways.STRIDE], curve[it * Ways.STRIDE + 1]) }
            if (room <= most) continue
            most = room
            first = curve
            onto = angle
            reached = reach
            if (room > BESIDE - 0.03f) break
        }
        val rest = abs(turn) - reached
        if (rest < 1e-4f) return first
        val more = max(1, round(rest / 0.22f).toInt())
        val points = first.copyOf(first.size + more * Ways.STRIDE)
        for (i in 1..more) {
            val angle = onto + way * rest * i / more
            val at = first.size + (i - 1) * Ways.STRIDE
            points[at] = x + cos(angle) * ring; points[at + 1] = z + sin(angle) * ring
            points[at + 2] = -sin(angle) * way; points[at + 3] = cos(angle) * way
        }
        return points
    }

    fun distance(px: Float, pz: Float) = hypot(px - x, pz - z) - radius

    companion object {
        /** From the edge of the ground to the middle of a road around it */
        const val BESIDE = 0.10f
        private const val STEPS = 12
        /** In radians: up to here a road leads straight to the door; and how far around it gets onto the circle */
        private const val STRAIGHT_IN = 0.45f
        private val REACHES = floatArrayOf(0.60f, 0.85f, 0.45f, 1.1f)
    }
}
