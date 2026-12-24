package com.unciv.ui

import com.unciv.logic.civilization.PlayerType
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.lens.ForeignIdentity
import com.unciv.view.GameView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class ForeignIdentityTest {
    private val game = TestGame().apply { makeHexagonalMap(5) }
    private val human = game.addCiv().apply { playerType = PlayerType.Human }
    private val other = game.addCiv()

    private fun at(x: Int, y: Int) = ForeignIdentity.of(GameView(game.gameInfo, human).tileMapView.getTile(game.getTile(x, y)))

    @Test
    fun `a foreign city and unit say who they are, our own and unseen ones nothing`() {
        game.addCity(human, game.getTile(-2, 0))
        val city = game.addCity(other, game.getTile(1, 0))
        game.addUnit("Warrior", other, game.getTile(0, 1)).health = 60
        game.addUnit("Warrior", human, game.getTile(-1, 0))
        human.cache.updateViewableTiles()

        val seen = at(1, 0).first()
        assertEquals(city.name, seen.name)
        assertTrue(seen.isCity)
        assertEquals(other.civID, seen.owner.civID)
        assertEquals(60, at(0, 1).single().health)
        assertTrue(at(-1, 0).isEmpty())
        assertTrue(at(-2, 0).isEmpty())
    }

    @Test
    fun `the second line says what kind of neighbour it is`() {
        human.diplomacyFunctions.makeCivilizationsMeet(other)
        assertEquals("{${other.civName}} ({Peace})", ForeignIdentity.describe(other, human))
        human.getDiplomacyManager(other)!!.declareWar()
        assertEquals("{${other.civName}} ({At war})", ForeignIdentity.describe(other, human))

        val cityState = game.addCiv(cityStateType = "Militaristic")
        human.diplomacyFunctions.makeCivilizationsMeet(cityState)
        assertEquals("{City-State} ({Militaristic})", ForeignIdentity.describe(cityState, human))
        cityState.allyCiv = human
        assertEquals("{City-State} ({Militaristic}), {Ally}: {${human.civName}}", ForeignIdentity.describe(cityState, human))
    }
}
