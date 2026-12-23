package com.unciv.logic.automation

import com.unciv.UncivGame
import com.unciv.logic.automation.unit.AutomationGuard
import com.unciv.logic.map.HexCoord
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.RedirectOutput
import com.unciv.testing.RedirectPolicy
import com.unciv.testing.TestGame
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(BaseTestRunner::class)
class AutomationGuardTest {
    private val game = TestGame().apply { makeHexagonalMap(4) }
    private val civ = game.addCiv()

    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    /** The unit to be swapped with cannot leave, as happened in a headless game: it threw from the last step */
    @Test
    @RedirectOutput(RedirectPolicy.Discard)
    fun aSwapWithAUnitThatCannotLeaveIsCalledOff() {
        val escort = game.addUnit("Warrior", civ, game.getTile(0, 0))
        val other = game.addUnit("Warrior", civ, game.getTile(1, 0))
        other.currentMovement = 0f
        escort.movement.swapMoveToTile(other.getTile())
        assertEquals(game.getTile(0, 0), escort.getTile())
        assertEquals(game.getTile(1, 0), other.getTile())
        for (unit in listOf(escort, other)) assertTrue(unit in unit.getTile().getUnits())
    }

    @Test
    @RedirectOutput(RedirectPolicy.Discard)
    fun aFailureLeavesTheUnitOnATileAndTheTurnGoingOn() {
        val unit = game.addUnit("Warrior", civ, game.getTile(0, 0))
        val before = AutomationGuard.failures
        AutomationGuard.run(civ, unit, "Test") {
            unit.removeFromTile() // half way through a move
            throw IllegalStateException("on purpose")
        }
        assertEquals(before + 1, AutomationGuard.failures)
        assertTrue(unit in unit.getTile().getUnits())
    }
}
