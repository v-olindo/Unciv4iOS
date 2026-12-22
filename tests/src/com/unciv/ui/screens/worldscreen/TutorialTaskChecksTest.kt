package com.unciv.ui.screens.worldscreen

import com.unciv.UncivGame
import com.unciv.logic.map.HexCoord
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.After
import org.junit.Assert
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class TutorialTaskChecksTest {
    /** [TestGame] replaces global state that other tests rely on */
    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    @Test
    fun aLoneCapitalIsNoTradeRoute() {
        val testGame = TestGame()
        testGame.makeHexagonalMap(3)
        val civ = testGame.addCiv(isPlayer = true)
        testGame.addCity(civ, testGame.getTile(HexCoord.Zero))
        civ.cache.updateCitiesConnectedToCapital()
        Assert.assertFalse(TutorialTaskChecks.hasTradeRoute(civ))
    }
}
