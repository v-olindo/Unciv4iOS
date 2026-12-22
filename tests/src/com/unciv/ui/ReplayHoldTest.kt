package com.unciv.ui

import com.unciv.ui.screens.worldscreen.ReplayHold
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReplayHoldTest {
    @Test
    fun holdsWhileReplayingButNotForever() {
        val hold = ReplayHold(10_000)
        assertFalse(hold.isHolding(false, 0))
        assertTrue(hold.isHolding(true, 1000))
        assertTrue(hold.isHolding(true, 10_000))
        assertFalse(hold.isHolding(true, 11_000))
        // The next replay counts from its own start
        assertFalse(hold.isHolding(false, 12_000))
        assertTrue(hold.isHolding(true, 13_000))
    }
}
