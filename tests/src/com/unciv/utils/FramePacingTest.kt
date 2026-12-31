package com.unciv.utils

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FramePacingTest {
    private var time = 5_000_000_000L
    private val pacing = FramePacing { time }

    @Test
    fun `nothing is drawn for nothing`() = assertFalse(pacing.wantsNext(isTouched = false))

    @Test
    fun `frames follow each other while touched and for half a second after`() {
        assertTrue(pacing.wantsNext(isTouched = true))
        time += 10_000_000_000L // held still
        assertTrue(pacing.wantsNext(isTouched = true))
        time += FramePacing.AFTER_TOUCH_NANOS
        assertTrue(pacing.wantsNext(isTouched = false))
        time += 1
        assertFalse(pacing.wantsNext(isTouched = false))
        time -= 1000
        assertFalse("It is over until the next touch", pacing.wantsNext(isTouched = false))
    }
}
