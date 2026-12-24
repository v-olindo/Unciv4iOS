package com.unciv.ui.screens.worldscreen.worldmap.map3d

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FlagCrowdTest {
    private fun scaleOf(isCrowded: Boolean) = 0.8f * if (isCrowded) 0.68f else 1f

    /** Where flags are on the screen in a close-up of a city with an army around it: some of it beside the camera, thousands of units to the left */
    private val places = (0 until 11).map { 20f + it * 30f } + (0 until 7).map { -1400f - it * 80f }

    /** As they were counted once: by their place in a layer that is scaled itself */
    private fun oldCount(isCrowded: Boolean) = places.count { it / scaleOf(isCrowded) >= -2500f }

    @Test
    fun `flags whose number depends on their size are not laid out for ever`() {
        // With the usual size there are too many, with the small one too few: neither is ever right, which was a StackOverflowError
        assertTrue(oldCount(false) > FlagCrowd.MANY_FLAGS)
        assertTrue(oldCount(true) <= FlagCrowd.FEW_FLAGS)
        val crowd = FlagCrowd()
        repeat(50) {
            var times = 0
            crowd.settle { times++; oldCount(it) }
            assertTrue(times in 1..2)
        }
    }

    @Test
    fun `flags in view are the same whatever their size, and what is beside the camera is not among them`() {
        for (isCrowded in listOf(true, false)) {
            val scale = scaleOf(isCrowded)
            assertEquals(11, places.count { FlagCrowd.isInView(it / scale * scale, 300f, 393f, 852f) })
        }
        assertFalse(FlagCrowd.isInView(Float.NaN, 0f, 393f, 852f))
        assertFalse(FlagCrowd.isInView(100f, Float.POSITIVE_INFINITY, 393f, 852f))
        assertTrue(FlagCrowd.isInView(-10f, 860f, 393f, 852f))
    }

    @Test
    fun `it takes many to make them small and few to make them large again`() {
        val crowd = FlagCrowd()
        fun of(count: Int): Boolean { crowd.settle { count }; return crowd.isCrowded }
        assertFalse(of(16))
        assertTrue(of(17))
        assertTrue(of(13))
        assertFalse(of(12))
        assertFalse(of(16))
        // Laid out in the end as it is told
        var last: Boolean? = null
        crowd.settle { last = it; 30 }
        assertEquals(crowd.isCrowded, last)
    }

    @Test
    fun `people get into their boat at the edge of the water, not before`() {
        val way = intArrayOf(7, 8, 9)
        assertEquals(listOf(7, 7, 8, 8, 9, 9), listOf(0f, 0.49f, 0.51f, 1.49f, 1.51f, 2f).map { tileOnWay(way, it) })
        assertEquals(9, tileOnWay(way, 5f))
        assertEquals(7, tileOnWay(way, -1f))

        assertEquals(0f, Shore.awayFrom(1f), 0.001f)
        assertEquals(0.4f, Shore.awayFrom(0.6f), 0.001f)
        assertEquals(0.4f, Shore.awayFrom(1.4f), 0.001f)

        val fight = Fight3D(null, null, 9, 10)
        assertEquals(-1, fight.attackerTile)
        fight.way = way
        fight.begin(
            Fight3D.Outcome(0, 10, attackerDies = false, defenderDies = true, isRanged = false, advances = true, isGunpowder = true),
            floatArrayOf(0f, 1.5f, 3f), FloatArray(3), 4.5f, 0f
        )
        val tiles = ArrayList<Int>()
        do if (tiles.lastOrNull() != fight.attackerTile) tiles.add(fight.attackerTile) while (fight.advance(0.02f))
        assertEquals(listOf(7, 8, 9, 10), tiles)
    }
}
