package com.unciv.ui

import com.unciv.ui.screens.worldscreen.worldmap.AfterMoveAction
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AfterMoveActionTest {
    private fun AfterMoveAction.frames(count: Int, delta: Float = 0.05f) = (1..count).any { act(delta) }

    @Test
    fun waitsForTheMoveAndAShortPause() {
        var moving = true
        var runs = 0
        val action = AfterMoveAction({ moving }) { runs++ }
        assertFalse(action.frames(40))
        moving = false
        assertFalse(action.frames(5))
        assertTrue(action.frames(4))
        assertEquals(1, runs)
    }

    @Test
    fun slowFramesDoNotCutTheMoveShort() {
        var runs = 0
        val action = AfterMoveAction({ true }) { runs++ }
        assertFalse(action.frames(60, delta = 0.5f))
        assertEquals(0, runs)
    }

    @Test
    fun doesNotWaitForeverForAMove() {
        var runs = 0
        val action = AfterMoveAction({ true }) { runs++ }
        assertTrue(action.frames(130))
        assertEquals(1, runs)
    }
}
