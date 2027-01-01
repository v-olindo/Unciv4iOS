package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.logic.battle.CityCombatant
import com.unciv.logic.city.City
import com.unciv.logic.city.CityFlags
import com.unciv.logic.civilization.Civilization
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.CityChronicle
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityCondition
import com.unciv.view.ForeignCityView
import com.unciv.view.GameView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** What the 3D map shows of how a city fares */
@RunWith(GdxTestRunner::class)
class CityLifeTest {
    private val game = TestGame()
    private lateinit var owner: Civilization
    private lateinit var other: Civilization
    private lateinit var city: City

    @Before
    fun found() {
        game.makeHexagonalMap(4)
        owner = game.addCiv(isPlayer = true)
        other = game.addCiv()
        city = game.addCity(owner, game.tileMap[0, 0], initialPopulation = 5)
        // The cached ruleset has its costs worked out only if a test before this one happened to do so
        game.ruleset.buildings["The Great Library"]!!.cost = 185
    }

    private fun seenBy(viewer: Civilization): ForeignCityView = GameView(game.gameInfo, viewer).getForeignCityView(city)
    private fun conditionFor(viewer: Civilization) = CityCondition.of(seenBy(viewer), city.health)

    private fun start(building: String, share: Float) = city.cityConstructions.run {
        constructionQueue.clear()
        constructionQueue.add(building)
        inProgressConstructions[building] = (game.ruleset.buildings[building]!!.getProductionCost(owner, city) * share).toInt()
    }

    @Test
    fun `others cannot see what is being built`() {
        start("The Great Library", 0.5f)
        assertEquals("The Great Library", conditionFor(owner).work)
        assertNull(conditionFor(other).work)
        assertEquals(0, conditionFor(other).progress)
    }

    @Test
    fun `a building site is pegged out as soon as it is chosen and then grows`() {
        start("The Great Library", 0f)
        assertEquals("The Great Library", conditionFor(owner).work)
        assertEquals(0, conditionFor(owner).progress)
        val stages = listOf(0.1f, 0.3f, 0.6f, 0.9f).map { share ->
            start("The Great Library", share)
            conditionFor(owner).progress
        }
        assertEquals(listOf(1, 2, 3, 4), stages)
    }

    @Test
    fun `damage shows in steps and heals`() {
        val most = CityCombatant(city).getMaxHealth()
        val steps = listOf(1f, 0.8f, 0.6f, 0.5f, 0.1f, 1f).map { share ->
            city.health = (most * share).toInt()
            conditionFor(other).damage
        }
        assertEquals(listOf(0, 0, 1, 2, 3, 0), steps)
    }

    @Test
    fun `trouble and joy are seen by all`() {
        city.setFlag(CityFlags.Resistance, 3)
        assertTrue(conditionFor(other).isResisting)
        city.setFlag(CityFlags.WeLoveTheKing, 3)
        assertTrue(conditionFor(other).isFestive)
        city.isPuppet = true
        assertTrue(conditionFor(other).isPuppet)
    }

    @Test
    fun `only the player's own successes are celebrated, once`() {
        val chronicle = CityChronicle()
        val tiles = game.tileMap.tileList
        fun news(viewer: Civilization) = GameView(game.gameInfo, viewer).let { view -> chronicle.update(tiles.map { view.tileMapView.getTile(it) }, view.civView) { it.position().let { at -> tiles.indexOfFirst { tile -> tile.position == at } } } }

        assertTrue("Nothing to compare with yet", news(owner).isEmpty())
        city.cityConstructions.addBuilding("Library")
        city.cityConstructions.addBuilding("The Great Library")
        city.population.setPopulation(6)
        val event = news(owner).single()
        assertEquals("The Great Library", event.building)
        assertTrue(event.isWonder && event.hasGrown)
        assertTrue(news(owner).isEmpty())

        city.cityConstructions.addBuilding("National Epic")
        assertTrue("Wonders of the nation are celebrated like those of the world", news(owner).single().isWonder)

        city.population.setPopulation(7)
        assertTrue("Not one's own", news(other).isEmpty())
    }
}
