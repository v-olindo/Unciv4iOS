package com.unciv.ui.screens.worldscreen.worldmap.map3d

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LandingTest {
    private val shore = 0.8f
    /** Two tiles are this far apart */
    private val distance = 1.732f

    @Test
    fun `those who shoot stay in the boat, and it stays in the water`() {
        val landing = Landing(shore, isFromBoat = true, shoots = true)
        assertFalse(landing.lands(0.33f, 0.93f))
        for (usual in listOf(0.33f, 0.58f, 1.2f)) {
            val contact = landing.contact(usual, distance - 0.5f)
            assertTrue(contact < shore)
            assertFalse(landing.isAshore(contact))
        }
    }

    @Test
    fun `those with blades get out and strike on the beach`() {
        val landing = Landing(shore, isFromBoat = true, shoots = false)
        assertTrue(landing.lands(0.58f, 1.0f))
        val contact = landing.contact(0.58f, 1.0f)
        assertTrue("On dry land", contact > shore)
        assertTrue("Not among the others", contact <= 1.0f)
        assertTrue(landing.isAshore(contact))
        assertTrue(landing.mooring < shore)
        assertFalse("They leave the boat only once it lies there", landing.isAshore(landing.mooring))
    }

    @Test
    fun `where there is no room on the beach they fight from the boat`() {
        val landing = Landing(1.1f, isFromBoat = true, shoots = false)
        assertFalse(landing.lands(0.73f, 0.73f))
        assertEquals(0.73f, landing.contact(0.73f, 0.73f), 0.001f)
    }

    @Test
    fun `nobody walks on the water to get at a ship`() {
        val landing = Landing(0.7f, isFromBoat = false, shoots = false)
        assertTrue(landing.contact(0.9f, 1.0f) < 0.7f)
        assertFalse(landing.isAshore(0.6f))
    }

    @Test
    fun `out of the boat for the blow and back into it, in time to see it`() {
        val fight = Fight3D(null, null, 0, 1)
        fight.landing = Landing(shore, isFromBoat = true, shoots = false)
        fight.begin(Fight3D.Outcome(10, 10, attackerDies = false, defenderDies = false, isRanged = false, advances = false, isGunpowder = false), floatArrayOf(0f), floatArrayOf(0f), distance, 0f)
        val usual = Fight3D(null, null, 0, 1)
        usual.begin(Fight3D.Outcome(10, 10, attackerDies = false, defenderDies = false, isRanged = false, advances = false, isGunpowder = false), floatArrayOf(0f), floatArrayOf(0f), distance, 0f)
        assertTrue(fight.impact > usual.impact + 0.2f)
        assertTrue(fight.impact < 2f)
    }
}
