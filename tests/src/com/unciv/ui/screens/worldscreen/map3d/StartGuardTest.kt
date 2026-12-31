package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.StartGuard
import com.unciv.ui.screens.worldscreen.worldmap.map3d.StartGuard.Advice
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class StartGuardTest {
    /** What is on the disk. A new guard on the same note is a new start of the game; one that is just forgotten has been killed. */
    private var note = ""
    private var writes = 0

    private fun launch() = StartGuard({ note }, { note = it; writes++ })
    private fun playing(isEconomy: Boolean = false, expected: Advice = Advice.None) = launch().also {
        assertEquals(expected, it.judge(isEconomy))
        it.starting()
        it.running()
    }

    @Test
    fun `nothing is held against a first start or a proper end`() {
        val guard = playing()
        guard.toBackground()
        assertEquals("", note)
        assertEquals(Advice.None, launch().judge(false))
    }

    @Test
    fun `an end during the first frame means the flat map, until asked again`() {
        launch().apply { judge(false); starting() }
        val second = launch()
        assertEquals(Advice.Flat, second.judge(false))
        assertTrue(second.isBlocked)
        // Told once, but it stays that way
        val third = launch()
        assertEquals(Advice.None, third.judge(false))
        assertTrue(third.isBlocked)
        third.tryAgain()
        assertFalse(third.isBlocked)
        third.starting()
        third.running()
        third.toBackground()
        launch().apply { assertEquals(Advice.None, judge(false)); assertFalse(isBlocked) }
    }

    @Test
    fun `nothing is held against 3D if something else is known to have ended the game`() {
        launch().apply { judge(false); starting() }
        val second = launch()
        assertEquals(Advice.None, second.judge(false, isExplained = true))
        assertFalse(second.isBlocked)
        // Also if no game is opened this time
        assertEquals(Advice.None, launch().judge(false))
        assertEquals("", note)
    }

    @Test
    fun `failing again after trying again is noticed again`() {
        launch().apply { judge(false); starting() }
        launch().apply { judge(false); tryAgain(); starting() }
        assertEquals(Advice.Flat, launch().judge(false))
    }

    @Test
    fun `one end while playing is forgiven, the second in a row makes it simpler, two more flat`() {
        playing()
        playing()
        playing(expected = Advice.Economy).also { assertFalse(it.isBlocked) }
        playing(isEconomy = true)
        val last = launch()
        assertEquals(Advice.Flat, last.judge(true))
        assertTrue(last.isBlocked)
    }

    @Test
    fun `a session that ends well in between starts the count anew`() {
        playing()
        playing().toBackground()
        playing()
        assertEquals(Advice.None, launch().judge(false))
    }

    @Test
    fun `being ended in the background means nothing, after coming back it counts again`() {
        val guard = playing()
        guard.toBackground()
        assertEquals("", note)
        guard.toForeground()
        assertTrue(note.startsWith("Running"))
        guard.toBackground()
        guard.toBackground()
        guard.toForeground()
        assertTrue(note.startsWith("Running"))
    }

    @Test
    fun `leaving during the first frame does not count, being ended there after coming back does`() {
        val guard = launch().apply { judge(false); starting() }
        guard.toBackground()
        assertEquals(Advice.None, launch().judge(false))
        guard.toForeground()
        assertEquals(Advice.Flat, launch().judge(false))
    }

    @Test
    fun `a failure that was dealt with leaves no trace, also after the background`() {
        val guard = launch().apply { judge(false); starting(); stopped() }
        assertEquals("", note)
        guard.toBackground()
        guard.toForeground()
        assertEquals("", note)
    }

    @Test
    fun `the benchmark does not count`() {
        val guard = playing()
        guard.isSuspended = true
        guard.starting()
        guard.running()
        assertEquals("", note)
        guard.isSuspended = false
        guard.starting()
        assertTrue(note.startsWith("Starting"))
    }

    @Test
    fun `only the first question of a session has an answer`() {
        launch().apply { judge(false); starting() }
        val guard = launch()
        guard.judge(false)
        assertEquals(Advice.None, guard.judge(false))
    }

    @Test
    fun `it writes only when something changes`() {
        val guard = playing()
        val before = writes
        repeat(1000) { guard.running() }
        assertEquals(before, writes)
    }

    @Test
    fun `a damaged note is no reason for anything`() {
        for (damaged in listOf("?", "Running x y z", "\u0000\u0000", " ", "Idle -", "flat")) {
            note = damaged
            launch().judge(false)
        }
        note = "nonsense 7"
        assertEquals(Advice.None, launch().judge(false))
    }
}
