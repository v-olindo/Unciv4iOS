package com.unciv.ui

import com.unciv.logic.map.HexCoord
import com.unciv.ui.screens.worldscreen.ReturnView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ReturnViewTest {
    private val home = HexCoord(3, -2)

    private fun endedTurn() = ReturnView().apply { remember("game", 281, home) }

    @Test
    fun goesBackOnce() {
        val view = endedTurn()
        assertEquals(home, view.take("game", 282, isOnOwnOutcome = false))
        assertNull(view.take("game", 282, isOnOwnOutcome = false))
    }

    @Test
    fun staysAtOwnLossOrWin() {
        val view = endedTurn()
        assertNull(view.take("game", 282, isOnOwnOutcome = true))
        assertNull(view.take("game", 282, isOnOwnOutcome = false))
    }

    @Test
    fun staysWhereThePlayerWent() {
        val view = endedTurn()
        view.forget()
        assertNull(view.take("game", 282, isOnOwnOutcome = false))
    }

    @Test
    fun nothingCarriesOverToAnotherGame() {
        assertNull(endedTurn().take("other", 282, isOnOwnOutcome = false))
        assertNull(endedTurn().take("game", 290, isOnOwnOutcome = false))
    }
}
