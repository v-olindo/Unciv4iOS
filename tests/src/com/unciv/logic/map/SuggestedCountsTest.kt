package com.unciv.logic.map

import com.unciv.logic.civilization.PlayerType
import com.unciv.models.metadata.GameParameters
import com.unciv.models.metadata.Player
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class SuggestedCountsTest {
    @Before fun load() = RulesetCache.loadRulesets(noMods = true).let {}

    @Test fun aBiggerMapGetsMoreAndASmallerOneFewerButWhatWasPickedStays() {
        val ruleset = RulesetCache.getVanillaRuleset()
        val parameters = GameParameters()
        parameters.players = arrayListOf(Player("Babylon", PlayerType.Human), Player("Siam"), Player())

        SuggestedCounts.apply(parameters, MapSize.Predefined.Huge, ruleset)
        assertEquals(12, parameters.players.size)
        assertEquals(24, parameters.numberOfCityStates)

        SuggestedCounts.apply(parameters, MapSize.Predefined.Tiny, ruleset)
        assertEquals(4, parameters.players.size)
        assertEquals(8, parameters.numberOfCityStates)
        assertEquals(listOf("Babylon", "Siam"), parameters.players.take(2).map { it.chosenCiv })
    }

    @Test fun aCrowdedWorldHasMoreFilledWithRandomCivilizations() {
        val ruleset = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!
        val parameters = GameParameters()
        SuggestedCounts.apply(parameters, MapSize.Predefined.Huge, ruleset, isCrowded = true)
        assertEquals(20, parameters.players.size)
        assertEquals(30, parameters.numberOfCityStates)
        assertEquals(20, parameters.minNumberOfPlayers)
    }
}
