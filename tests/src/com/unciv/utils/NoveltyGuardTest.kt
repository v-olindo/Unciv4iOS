package com.unciv.utils

import com.unciv.utils.NoveltyGuard.Novelty
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class NoveltyGuardTest {
    /** What is on the disk. A new guard on the same note is a new start of the game; one that is just forgotten has been killed. */
    private var note = ""
    private var writes = 0

    private fun launch() = NoveltyGuard({ note }, { note = it; writes++ })
    private fun NoveltyGuard.play(frames: Int = NoveltyGuard.FRAMES) = repeat(frames) { endFrame() }

    @Test
    fun `what works is tried again at each start and leaves nothing behind`() {
        repeat(3) {
            val guard = launch()
            assertFalse(guard.isOff(Novelty.Screen))
            guard.beginTry(Novelty.Screen)
            assertEquals("trying-Screen", note)
            guard.beginTry(Novelty.GpuHints)
            guard.play()
            assertEquals("", note)
            assertNull(guard.lastFailure)
        }
    }

    @Test
    fun `an end during a try leaves out that one for good, and only that one`() {
        launch().apply { beginTry(Novelty.Screen); beginTry(Novelty.GpuHints) }
        val second = launch()
        assertTrue(second.isOff(Novelty.GpuHints))
        assertFalse(second.isOff(Novelty.Screen))
        assertEquals(Novelty.GpuHints, second.lastFailure)
        second.beginTry(Novelty.Screen)
        second.play()
        // Told once, but it stays that way
        val third = launch()
        assertTrue(third.isOff(Novelty.GpuHints))
        assertNull(third.lastFailure)
        assertEquals(listOf(Novelty.GpuHints), third.allOff())
    }

    @Test
    fun `an end before enough frames were shown counts, one after them does not`() {
        launch().apply { beginTry(Novelty.GpuHints); play(NoveltyGuard.FRAMES - 1) }
        assertTrue(launch().isOff(Novelty.GpuHints))
        note = ""
        launch().apply { beginTry(Novelty.GpuHints); play() }
        assertFalse(launch().isOff(Novelty.GpuHints))
    }

    @Test
    fun `frames are asked for until the try is over`() {
        val guard = launch()
        assertFalse(guard.endFrame())
        guard.beginTry(Novelty.Screen)
        repeat(NoveltyGuard.FRAMES - 1) { assertTrue(guard.endFrame()) }
        assertFalse(guard.endFrame())
    }

    @Test
    fun `both can fail, one after the other`() {
        launch().beginTry(Novelty.GpuHints)
        launch().apply { isOff(Novelty.Screen); beginTry(Novelty.Screen) }
        val guard = launch()
        assertEquals(Novelty.Screen, guard.lastFailure)
        assertEquals(setOf(Novelty.Screen, Novelty.GpuHints), guard.allOff().toSet())
        // Nothing is left to try, so nothing is noted
        val before = note
        guard.beginTry(Novelty.Screen)
        assertEquals(before, note)
    }

    @Test
    fun `leaving the game during a try is no failure, coming back goes on with it`() {
        launch().apply { beginTry(Novelty.GpuHints); toBackground() }
        assertFalse(launch().isOff(Novelty.GpuHints))
        launch().apply {
            beginTry(Novelty.GpuHints)
            toBackground()
            assertFalse(endFrame())
            toForeground()
        }
        assertTrue(launch().isOff(Novelty.GpuHints))
    }

    @Test
    fun `asked to try again it does so with the next start, and notices when it fails again`() {
        launch().beginTry(Novelty.GpuHints)
        launch().tryAgain()
        val guard = launch()
        assertFalse(guard.isOff(Novelty.GpuHints))
        guard.beginTry(Novelty.GpuHints)
        assertTrue(launch().isOff(Novelty.GpuHints))
    }

    @Test
    fun `a note nobody understands is no note`() {
        note = "something else"
        assertTrue(launch().allOff().isEmpty())
    }

    @Test
    fun `nothing is written while nothing is tried`() {
        launch().play(200)
        assertEquals(0, writes)
    }
}
