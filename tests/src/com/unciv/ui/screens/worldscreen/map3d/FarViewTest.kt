package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Armies
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Armies.Member
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class FarViewTest {
    private fun leaders(vararg members: Member, wrapWidth: Float = 0f) = Armies.leaders(members.toList(), 3f, wrapWidth)

    @Test
    fun `the strongest speaks for those near to it`() =
        assertArrayEquals(intArrayOf(1, 1, 1), leaders(Member("Rome", 0f, 0f, 5), Member("Rome", 2f, 0f, 30), Member("Rome", 4f, 1f, 10)))

    @Test
    fun `nations do not mix, and those far away are on their own`() =
        assertArrayEquals(intArrayOf(0, 1, 2), leaders(Member("Rome", 0f, 0f, 5), Member("Egypt", 1f, 0f, 30), Member("Rome", 9f, 0f, 10)))

    @Test
    fun `the chosen unit keeps its own badge`() =
        assertArrayEquals(intArrayOf(0, 2, 2), leaders(Member("Rome", 0f, 0f, 50, isAlone = true), Member("Rome", 1f, 0f, 5), Member("Rome", 2f, 0f, 10)))

    @Test
    fun `an army on both sides of the seam of a wrapping world is one`() =
        assertArrayEquals(intArrayOf(0, 0), leaders(Member("Rome", 1f, 0f, 9), Member("Rome", 99.5f, 0f, 5), wrapWidth = 100f))

    @Test
    fun `groups grow on the way out, but not with every small step`() {
        assertTrue(Armies.reachAt(0.3f) > Armies.reachAt(0.5f))
        assertEquals(Armies.reachAt(0.500f), Armies.reachAt(0.501f), 0f)
    }
}
