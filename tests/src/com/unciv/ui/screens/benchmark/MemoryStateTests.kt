package com.unciv.ui.screens.benchmark

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class MemoryStateTests {
    private fun rounds(name: String, vararg values: Double) = values.map { mapOf(name to it) }

    @Test
    fun `what grows with every round is a leak`() {
        val leaks = MemoryState.findLeaks(rounds("liveShaders", 10.0, 12.0, 14.0, 16.0), true)
        assertEquals(listOf("liveShaders 12, 14, 16"), leaks)
        assertEquals(1, MemoryState.findLeaks(rounds("nativeBuffersMB", 40.0, 56.9, 58.9, 60.5), true).size)
    }

    @Test
    fun `what is loaded once or varies is none`() {
        assertTrue(MemoryState.findLeaks(rounds("liveManagedTextures", 10.0, 30.0, 30.0, 30.0), true).isEmpty())
        assertTrue(MemoryState.findLeaks(rounds("liveManagedTextures", 10.0, 30.0, 33.0, 31.0, 34.0), true).isEmpty())
        assertTrue(MemoryState.findLeaks(rounds("nativeBuffersMB", 40.0, 55.0, 55.1, 55.2), true).isEmpty())
        assertTrue("Java's heap varies", MemoryState.findLeaks(rounds("heapMB", 40.0, 50.0, 60.0, 70.0), true).isEmpty())
    }

    @Test
    fun `the size of the process only counts on a phone`() {
        val rounds = rounds("footprintMB", 700.0, 800.0, 900.0, 1000.0)
        assertEquals(1, MemoryState.findLeaks(rounds, true).size)
        assertTrue(MemoryState.findLeaks(rounds, false).isEmpty())
    }

    @Test
    fun `too few rounds tell nothing`() = assertTrue(MemoryState.findLeaks(rounds("liveMeshes", 1.0, 2.0, 3.0), true).isEmpty())
}
