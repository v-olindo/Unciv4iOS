package com.unciv.logic.automation

import com.unciv.UncivGame
import com.unciv.logic.civilization.diplomacy.AggressiveWorld
import com.unciv.logic.civilization.diplomacy.DiplomaticModifiers
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(BaseTestRunner::class)
class AggressiveWorldTest {
    private val game = TestGame().apply { makeHexagonalMap(3) }
    private val civ = game.addCiv()
    private val other = game.addCiv()
    private val diplomacy by lazy {
        civ.diplomacyFunctions.makeCivilizationsMeet(other)
        civ.getDiplomacyManager(other)!!
    }

    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    private fun bonusAfterLimit(): Float {
        diplomacy.setModifier(DiplomaticModifiers.DeclaredFriendshipWithOurAllies, 150f)
        AggressiveWorld.limit(diplomacy, DiplomaticModifiers.DeclaredFriendshipWithOurAllies)
        return diplomacy.diplomaticModifiers[DiplomaticModifiers.DeclaredFriendshipWithOurAllies.name]!!
    }

    @Test
    fun nothingChangesUnlessChosen() {
        assertFalse(game.gameInfo.gameParameters.aggressiveWorld)
        assertEquals(150f, bonusAfterLimit(), 0f)
        assertEquals(0f, AggressiveWorld.warMotivation(other), 0f)
    }

    @Test
    fun chosenItLimitsTheChainAndTemptsToWar() {
        game.gameInfo.gameParameters.aggressiveWorld = true
        assertEquals(15f, bonusAfterLimit(), 0f)
        assertEquals(20f, AggressiveWorld.warMotivation(other), 0f)
        assertEquals("Kept when the settings are copied", true, game.gameInfo.gameParameters.clone().aggressiveWorld)
    }
}
