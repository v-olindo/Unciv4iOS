package com.unciv.ui.screens.worldscreen

import com.unciv.UncivGame
import com.unciv.logic.map.HexCoord
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(BaseTestRunner::class)
class ReplayOverflowTest {
    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    @Test
    fun fightsNotPlayedBackAreToldOfWithTheirTiles() {
        val civ = TestGame().addCiv(isPlayer = true)
        fun told() = civ.notifications.filter { it.text.startsWith("And [") }
        ReplayOverflow.tell(civ, emptyList())
        assertTrue(told().isEmpty())
        ReplayOverflow.tell(civ, listOf(HexCoord(1, 0), HexCoord(2, 0), HexCoord(1, 0)))
        val notification = told().single()
        assertEquals("And [3] more attacks", notification.text)
        assertEquals("Each tile once", 2, notification.actions.size)
    }
}
