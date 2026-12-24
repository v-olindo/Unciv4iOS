package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildBudget
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class BuildBudgetTest {
    private val milli = 1_000_000L
    /** From nothing at all to an hour of rest */
    private val times = listOf(0L, 1L, 8 * milli, 16 * milli, 33 * milli, 200 * milli, 1000 * milli, 60_000 * milli, 3_600_000 * milli, Long.MAX_VALUE)

    @Test
    fun `however long ago the last frame was, building stays short`() {
        for (time in times) for (build in listOf(0L, 5 * milli, 400 * milli)) {
            val budget = BuildBudget.of(time, build, isSettling = false)
            assertTrue("$time after $build: $budget", budget in 8 * milli..10 * milli)
        }
    }

    @Test
    fun `it has a limit while the map fills too`() {
        for (time in times) for (isStill in listOf(false, true)) assertTrue(BuildBudget.of(time, 0, isSettling = true, isStill) in 40 * milli..600 * milli)
    }

    @Test
    fun `where drawing is slow it gets a little more`() {
        assertEquals(8 * milli, BuildBudget.of(16 * milli, 0, isSettling = false))
        assertEquals(9 * milli, BuildBudget.of(36 * milli, 0, isSettling = false))
        assertEquals(10 * milli, BuildBudget.of(200 * milli, 0, isSettling = false))
    }

    @Test
    fun `on the way to somewhere else it takes a little more on a slow device, and no more than usual on a quick one`() {
        assertEquals(8 * milli, BuildBudget.of(16 * milli, 0, isSettling = false, isFlying = true))
        assertEquals(40 * milli, BuildBudget.of(400 * milli, 0, isSettling = false, isFlying = true))
    }
}
