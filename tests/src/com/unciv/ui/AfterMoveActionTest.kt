package com.unciv.ui

import com.unciv.ui.screens.worldscreen.worldmap.AfterMoveAction
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AfterMoveActionTest {
    @Test
    fun waitsForTheMoveAndAShortPause() {
        var moving = true
        var runs = 0
        val action = AfterMoveAction({ moving }) { runs++ }
        assertFalse(action.act(0.5f))
        moving = false
        assertFalse(action.act(0.1f))
        assertTrue(action.act(0.2f))
        assertEquals(1, runs)
    }

    @Test
    fun doesNotWaitForeverForAMove() {
        var runs = 0
        val action = AfterMoveAction({ true }) { runs++ }
        assertFalse(action.act(1f))
        assertTrue(action.act(0.6f))
        assertEquals(1, runs)
    }
}
