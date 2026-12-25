package com.unciv.ui.screens.pickerscreens

import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.pickerscreens.policytree.PolicyForecast
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class PolicyForecastTest {
    private val testGame = TestGame().apply { makeHexagonalMap(3) }
    private val civ = testGame.addCiv(testGame.ruleset.nations["Rome"]!!, isPlayer = true)

    @Test
    fun `a citizen who would be moved off a place of faith is told of beforehand`() {
        for (tile in testGame.tileMap.values) testGame.setTileTerrain(tile.position, "Grassland")
        val city = testGame.addCity(civ, testGame.getTile(0, 0))
        testGame.gameInfo.currentPlayer = civ.civID
        testGame.gameInfo.currentPlayerCiv = civ
        // Faith but no food: put there by hand, the city would not choose it
        val shrine = testGame.getTile(1, 0)
        val improvement = testGame.ruleset.tileImprovements["Holy site"]!!
        testGame.setTileTerrain(shrine.position, "Desert")
        shrine.setImprovement(improvement.name)
        city.workedTiles = hashSetOf(shrine.position)
        city.cityStats.update()
        civ.policies.freePolicies = 1
        val worked = HashSet(city.workedTiles)

        val forecast = PolicyForecast.prepare(civ, testGame.ruleset.policies["Tradition"]!!)()

        assertEquals(listOf("Faith"), forecast.yields.map { it.name }.filter { it == "Faith" })
        assertTrue(forecast.moves.single().from.contains(improvement.name))
        assertEquals("nothing is changed", worked, city.workedTiles)
    }
}
