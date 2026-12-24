package com.unciv.logic.city

import com.unciv.logic.city.managers.ConquestForecast
import com.unciv.logic.civilization.Civilization
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.concurrent.thread

@RunWith(GdxTestRunner::class)
class ConquestForecastTest {
    private class Setup(val game: TestGame, val civ: Civilization, val city: City)

    private fun setUp(): Setup {
        val game = TestGame().apply { makeHexagonalMap(6) }
        val civ = game.addCiv(game.ruleset.nations["Rome"]!!, isPlayer = true)
        val enemy = game.addCiv(game.ruleset.nations["Greece"]!!)
        civ.diplomacyFunctions.makeCivilizationsMeet(enemy)
        civ.getDiplomacyManager(enemy)!!.declareWar()
        game.addCity(civ, game.getTile(-4, 0), initialPopulation = 5)
        game.addCity(enemy, game.getTile(4, 0))
        val city = game.addCity(enemy, game.getTile(1, 0), initialPopulation = 9)
        game.gameInfo.currentPlayerCiv = civ
        game.gameInfo.currentPlayer = civ.civID
        civ.cache.updateCivResources()
        civ.updateStatsForNextTurn()
        return Setup(game, civ, city)
    }

    private fun Setup.happiness(): Int {
        civ.cache.updateCivResources()
        civ.updateStatsForNextTurn()
        return civ.getHappiness()
    }

    @Test
    fun `the forecast is what the choice then does, to the point`() {
        val first = setUp()
        val before = first.happiness()
        val forecast = ConquestForecast.of(first.civ, first.city, mayAnnex = true)
        assertEquals("asking changes nothing", before, first.happiness())
        assertEquals(first.game.gameInfo.civilizations.size, 2)

        first.city.puppetCity(first.civ)
        assertEquals(forecast.puppet, first.happiness())

        val second = setUp()
        second.city.puppetCity(second.civ)
        second.city.annexCity()
        assertEquals(forecast.annex, second.happiness())

        second.city.isBeingRazed = true
        second.city.cityStats.update()
        assertEquals(forecast.raze, second.happiness())
    }

    @Test
    fun `the slow part runs elsewhere while the game goes on, and reaches nothing of it`() {
        val expected = setUp().run { ConquestForecast.of(civ, city, mayAnnex = true) }
        val setup = setUp()
        val tryOut = ConquestForecast.prepare(setup.civ, setup.city, mayAnnex = true)

        // The player does not wait: they choose while the copy is still being tried
        setup.city.puppetCity(setup.civ)
        val chosen = setup.happiness()
        val alertsBefore = setup.civ.popupAlerts.size

        var result: ConquestForecast? = null
        val worker = thread { result = tryOut() }
        worker.join(30_000)

        assertFalse("no deadlock", worker.isAlive)
        assertEquals(expected.annex, result!!.annex)
        assertEquals(expected.puppet, result!!.puppet)
        assertTrue("still a puppet, not annexed by the trial", setup.city.isPuppet)
        assertFalse(setup.city.isBeingRazed)
        assertEquals(chosen, setup.happiness())
        assertEquals(alertsBefore, setup.civ.popupAlerts.size)
    }
}
