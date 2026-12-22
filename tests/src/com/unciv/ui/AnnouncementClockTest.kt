package com.unciv.ui

import com.unciv.ui.screens.worldscreen.AnnouncementClock
import org.junit.Assert.assertEquals
import org.junit.Test

class AnnouncementClockTest {
    @Test
    fun runsDownWhenNothingCoversTheScreen() {
        val clock = AnnouncementClock(6000)
        assertEquals(6000L, clock.millisLeft(1000, 1000))
        assertEquals(0L, clock.millisLeft(1000, 7000))
    }

    @Test
    fun startsOverOnceThePopupIsGone() {
        val clock = AnnouncementClock(6000)
        clock.observe(true, 2000)
        assertEquals(6000L, clock.millisLeft(1000, 30000))
        clock.observe(false, 40000)
        assertEquals(6000L, clock.millisLeft(1000, 40000))
        assertEquals(1000L, clock.millisLeft(1000, 45000))
    }
}
