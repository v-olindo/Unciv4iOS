package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Route
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.sqrt

/** The way of a unit: through all its tiles, round the corners, gently off and to a halt, and never much longer than it used to take */
class RouteTest {
    private val s = sqrt(3f)
    private val xs = floatArrayOf(0f, 1.5f, 3f, 3f)
    private val zs = floatArrayOf(0f, s / 2, 0f, -s)
    private val meadow = Route(xs, zs, 0.3f, 2f, 3f)

    private class Slope(val at: Float) : Route.Land {
        override fun height(x: Float, z: Float) = x * at
        override fun going(progress: Float) = 1f
    }

    @Test
    fun itBeginsAndEndsInTheMiddleOfItsTiles() {
        meadow.at(0f)
        assertEquals(0f, meadow.atX, 1e-3f)
        assertEquals(0f, meadow.atProgress, 1e-3f)
        meadow.at(meadow.seconds)
        assertEquals(3f, meadow.atX, 1e-3f)
        assertEquals(-s, meadow.atZ, 1e-3f)
        assertEquals(3f, meadow.atProgress, 1e-3f)
        assertEquals(2f, meadow.seconds, 1e-3f)
        // Stays there, for those who come later
        meadow.at(9f)
        assertEquals(-s, meadow.atZ, 1e-3f)
    }

    @Test
    fun itPassesThroughEveryTileNearItsMiddle() {
        for (i in xs.indices) {
            val nearest = (0..400).minOf { meadow.at(meadow.seconds * it / 400); hypot(meadow.atX - xs[i], meadow.atZ - zs[i]) }
            assertTrue("$nearest from the middle of tile $i", nearest < 0.24f)
        }
    }

    @Test
    fun itTurnsAndStartsWithoutAJerk() {
        var x = 0f
        var z = 0f
        var speed = 0f
        var direction = Float.NaN
        val steps = 200
        for (i in 0..steps) {
            meadow.at(meadow.seconds * i / steps)
            val now = hypot(meadow.atX - x, meadow.atZ - z) * steps / meadow.seconds
            if (i > 1) assertTrue("from $speed to $now at $i", abs(now - speed) < 0.75f)
            val towards = Math.toDegrees(kotlin.math.atan2(meadow.alongX.toDouble(), meadow.alongZ.toDouble())).toFloat()
            if (!direction.isNaN()) assertTrue("turns by ${Route.turnBetween(direction, towards)} at $i", abs(Route.turnBetween(direction, towards)) < 14f)
            x = meadow.atX
            z = meadow.atZ
            speed = now
            direction = towards
        }
    }

    @Test
    fun uphillIsSlowerButNotForEver() {
        val flat = Route(xs, zs, 0.3f, 2f, 3f, Slope(0f), 2.8f, 1.3f)
        val steep = Route(xs, zs, 0.3f, 2f, 3f, Slope(0.5f), 2.8f, 1.3f)
        assertTrue(steep.seconds > flat.seconds * 1.1f)
        assertTrue(steep.seconds <= flat.seconds * Route.MOST_HARDSHIP + 1e-3f)
        // Half way through the climb the one on the slope is behind
        flat.at(1f)
        steep.at(1f)
        assertTrue(steep.atProgress < flat.atProgress)
    }

    @Test
    fun longWaysTakeLittleLonger() {
        assertTrue(Route.secondsFor(1, 0.92f, 0.8f) < 1f)
        assertTrue(Route.secondsFor(4, 0.70f, 0.8f) < 1.8f)
        assertTrue(Route.secondsFor(40, 1.38f, 0.8f) <= Route.LONGEST)
        // A railway remembers stops many tiles apart, a scout on roads many steps
        val far = Route(FloatArray(30) { it * 1.5f }, FloatArray(30), 0.3f, 2.6f, 3f)
        far.at(1.3f)
        assertEquals(14.5f, far.atProgress, 0.3f)
    }

    @Test
    fun turnsGoTheShortWay() {
        assertEquals(20f, Route.turnBetween(350f, 10f), 1e-3f)
        assertEquals(-20f, Route.turnBetween(10f, 350f), 1e-3f)
        assertEquals(0f, Route.delayFor(40f, 520f), 0f)
        assertTrue(Route.delayFor(180f, 520f) <= 0.35f)
    }
}
