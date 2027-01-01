package com.unciv.ui

import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.models.stats.Stat
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worker.ImprovementChoices
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(BaseTestRunner::class)
class ImprovementChoicesTest {
    private val game = TestGame()
    private lateinit var worker: MapUnit
    private lateinit var tile: Tile

    @Before
    fun setUp() {
        game.makeHexagonalMap(3, "Grassland")
        val civ = game.addCiv(isPlayer = true)
        game.gameInfo.currentPlayerCiv = civ
        game.gameInfo.currentPlayer = civ.civName
        for (tech in listOf("Agriculture", "Mining", "Bronze Working", "Calendar")) civ.tech.addTechnology(tech)
        game.addCity(civ, game.getTile(0, 0))
        tile = game.getTile(1, 0)
        worker = game.addUnit("Worker", civ, tile)
    }

    private fun choices() = ImprovementChoices(tile, worker)
    private fun ImprovementChoices.named(name: String) = choices.firstOrNull { it.improvement.name == name }

    @Test
    fun yieldsBeforeAndAfter() {
        val farm = choices().named("Farm")!!
        val food = farm.changes.single { it.stat == Stat.Food }
        assertEquals(2f, food.before)
        assertEquals(3f, food.after)
        assertTrue(farm.turns > 0)
    }

    @Test
    fun whatNeedsResearchSaysWhich() {
        val road = choices().named("Road")!!
        assertTrue(road.problems.any { it.first == "Research [The Wheel] first" })
    }

    @Test
    fun underForestTheRemovalIsPartOfTheChoice() {
        tile.addTerrainFeature("Forest")
        tile.tileResource = game.ruleset.tileResources["Wine"]
        tile.setTerrainTransients()
        val choices = choices()
        val plantation = choices.named("Plantation")!!
        assertEquals("Remove Forest", plantation.removalFirst?.name)
        assertEquals("Wine", plantation.provides)
        assertTrue(plantation.isAvailable)
        assertEquals(choices.turnsFor(plantation.removalFirst!!) + choices.turnsFor(plantation.improvement), plantation.turns)
        assertEquals("Plantation" to ImprovementChoices.Reason.Resource, choices.recommended)

        choices.start(plantation)
        assertEquals("Remove Forest", tile.improvementInProgress)
        
    }

    @Test
    fun workUnderwayIsKeptAndNothingIsRecommendedInItsPlace() {
        choices().run { start(named("Farm")!!) }
        tile.doWorkerTurn(worker)
        val choices = choices()
        assertEquals("Farm", choices.inProgress)
        assertEquals(tile.turnsToImprovement, choices.named("Farm")!!.turns)
        assertNull(choices.recommended)
        assertTrue(choices.progress() > 0f)

        choices.start(choices.named("Farm")!!) // choosing it again must not start over
        assertEquals(choices.named("Farm")!!.turns, tile.turnsToImprovement)
    }

    @Test
    fun stoppingLosesTheWork() {
        choices().run { start(named("Farm")!!) }
        choices().stop()
        assertNull(tile.improvementInProgress)
        assertNotNull(choices().named("Farm"))
    }
}
