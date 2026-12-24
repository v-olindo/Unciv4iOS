package com.unciv.ui.screens.worldscreen.worldmap.map3d

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin

class SinkingTest {
    private val steps = (0..100).map { it / 100f }
    /** Length and height of a low, long one, of one with high masts, and of a boat */
    private val hulls = listOf(1.5f to 0.12f, 1.1f to 0.9f, 0.4f to 0.3f)

    /** Height of a point of the hull or its superstructure over the water */
    private fun Sinking.heightOf(along: Float, up: Float, length: Float, height: Float): Float {
        val angle = Math.toRadians(pitch.toDouble()).toFloat()
        return along * length / 2 * sin(angle) + up * height * cos(angle) - depth(length, height)
    }

    @Test
    fun `nothing of her is left above the water, and before that there always is`() {
        for (way in Sinking.Way.values()) for ((length, height) in hulls) {
            val sinking = Sinking()
            val last = if (way == Sinking.Way.Stern) 1f else -1f
            sinking.at(1f, way, 3)
            for (along in listOf(-1f, 0f, 1f)) for (up in listOf(0f, 1f))
                assertTrue("$way $length", sinking.heightOf(along, up, length, height) <= 0f)
            // Not gone before the fire is
            sinking.at(0.6f, way, 3)
            assertTrue("$way $length is gone too soon", sinking.heightOf(last, 1f, length, height) > 0f)
        }
    }

    @Test
    fun `the end that goes first is under long before the other`() {
        for (way in Sinking.Way.values()) {
            val first = if (way == Sinking.Way.Stern) -1f else 1f
            val sinking = Sinking().at(0.55f, way, 8)
            assertTrue(sinking.heightOf(first, 1f, 1.5f, 0.12f) < 0f)
            assertTrue(sinking.heightOf(-first, 0f, 1.5f, 0.12f) > 0f)
        }
    }

    @Test
    fun `she goes down smoothly and never comes up again`() {
        for (way in Sinking.Way.values()) for ((length, height) in hulls) {
            val sinking = Sinking().at(0f, way, 5)
            assertEquals(0f, sinking.depth(length, height), 0.001f)
            assertEquals(0f, sinking.list, 0.001f)
            assertEquals(0f, sinking.pitch, 0.001f)
            var depth = 0f
            var pitch = 0f
            for (t in steps) {
                sinking.at(t, way, 5)
                val now = sinking.depth(length, height)
                assertTrue(now >= depth - 0.0001f && now - depth < 0.06f * (length + height))
                assertTrue(abs(sinking.pitch - pitch) < 3f)
                depth = now
                pitch = sinking.pitch
            }
        }
    }

    @Test
    fun `submarines dive, others lean over and do not all go the same way`() {
        val ways = (0 until 60).map { Sinking.wayOf(false, it) }.toSet()
        assertEquals(setOf(Sinking.Way.Stern, Sinking.Way.Bow), ways)
        assertTrue((-5..60).all { Sinking.wayOf(true, it) == Sinking.Way.Dive })
        assertTrue(Sinking().at(1f, Sinking.Way.Dive, 1).ahead > 0.2f)
        assertEquals(0f, Sinking().at(1f, Sinking.Way.Bow, 1).ahead, 0f)
        assertTrue(Sinking().at(1f, Sinking.Way.Bow, 1).list * Sinking().at(1f, Sinking.Way.Bow, 2).list < 0f)
        assertTrue(abs(Sinking().at(0.4f, Sinking.Way.Stern, 2).list) > 10f)
    }

    @Test
    fun `in a fight that is played fast there is still time to see it`() {
        assertTrue(Sinking.seconds(isQuick = true, speed = 1f) < Sinking.seconds(isQuick = false, speed = 1f))
        for (isQuick in listOf(true, false)) assertTrue(Sinking.seconds(isQuick, 2.25f) / 2.25f > 1.15f)
    }

    @Test
    fun `whoever withdraws is gone when the blow lands, and nobody is hit`() {
        val fight = Fight3D(null, null, 0, 1)
        fight.refuge = com.badlogic.gdx.math.Vector2(1.5f, 0f)
        fight.begin(
            Fight3D.Outcome(0, 0, attackerDies = false, defenderDies = false, isRanged = false, advances = false, isGunpowder = true, weapon = Weapon.Shell, isWithdrawal = true),
            floatArrayOf(0f), floatArrayOf(0f), 1.5f, 0f
        )
        var slips: Float? = null
        var missed: Float? = null
        var seconds = 0f
        do {
            if (slips == null && fight.isSlippingAway) slips = seconds
            if (missed == null && fight.hasMissed) missed = seconds
            assertTrue(!fight.hasAttackerBeenHit)
            seconds += 0.02f
        } while (fight.advance(0.02f) && seconds < 20f)
        assertTrue(missed!! > slips!!)
        assertTrue("Has time to get there", seconds > slips + Fight3D.SLIP_SECONDS - 0.05f)
        assertTrue(seconds < 5f)
    }
}
