package com.unciv.utils

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FramePacingTest {
    private var time = 5_000_000_000L
    private val pacing = FramePacing { time }

    @Test
    fun `full rate while anything goes on and for a while after, half of it when only the scenery moves`() {
        assertEquals(120, pacing.rate(isTouched = false, isAtRest = true, full = 120))
        time += FramePacing.LIVELY_NANOS
        assertEquals(120, pacing.rate(isTouched = false, isAtRest = true, full = 120))
        time += 1
        assertEquals(60, pacing.rate(isTouched = false, isAtRest = true, full = 120))
        // At once, not only with the next picture but one
        assertEquals(120, pacing.rate(isTouched = true, isAtRest = true, full = 120))
        time += FramePacing.LIVELY_NANOS + 1
        assertEquals(120, pacing.rate(isTouched = false, isAtRest = false, full = 120))
        time += FramePacing.LIVELY_NANOS + 1
        assertEquals("A display that cannot do more", 60, pacing.rate(isTouched = false, isAtRest = true, full = 60))
    }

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
