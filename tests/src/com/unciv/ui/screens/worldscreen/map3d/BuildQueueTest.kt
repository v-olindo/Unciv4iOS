package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildQueueProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BuildQueueTest {
    @Test
    fun `work is spread over frames, and what was begun is finished first`() {
        val queue = BuildQueueProbe()
        queue.wanted += listOf("near" to 5, "far" to 2)
        queue.frame(budget = 3)
        assertEquals(listOf("near", "near", "near"), queue.log)
        // Something more important has come up
        queue.wanted.add(0, "nearer" to 1)
        queue.frame(budget = 4)
        assertEquals(listOf("near", "near", "nearer", "far"), queue.log)
        assertTrue(queue.isBusy)
        queue.frame(budget = 4)
        assertEquals(listOf("far"), queue.log)
        assertFalse(queue.isBusy)
    }

    @Test
    fun `at least one step is made, however slow it is`() {
        val queue = BuildQueueProbe()
        queue.wanted += "large" to 2
        queue.frame(budget = 0)
        queue.frame(budget = 0)
        assertFalse(queue.isBusy)
    }

    @Test
    fun `nothing happens while it is paused, and then it goes on`() {
        val queue = BuildQueueProbe()
        queue.wanted += "chunk" to 2
        queue.frame(budget = 1)
        queue.isPaused = true
        queue.frame(budget = 10)
        assertEquals(emptyList<String>(), queue.log)
        queue.isPaused = false
        queue.frame(budget = 10)
        assertEquals(listOf("chunk"), queue.log)
    }

    @Test
    fun `what is abandoned is told so once and begun anew`() {
        val queue = BuildQueueProbe()
        queue.wanted += "chunk" to 3
        queue.frame(budget = 1)
        queue.abandon()
        queue.abandon()
        assertEquals(listOf("chunk"), queue.abandoned)
        queue.frame(budget = 10)
        assertEquals(3, queue.log.size)
    }

    @Test
    fun `a job that fails is not tried again and again`() {
        val queue = BuildQueueProbe()
        queue.wanted += "broken" to -1
        assertTrue(runCatching { queue.frame(budget = 5) }.isFailure)
        assertFalse(queue.isBusy)
        assertEquals(listOf("broken"), queue.abandoned)
    }
}
