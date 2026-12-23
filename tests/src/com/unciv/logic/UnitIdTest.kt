package com.unciv.logic

import com.unciv.logic.BackwardCompatibility.ensureUnitIds
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** The 3D map, notifications and more look units up by their id alone, whoever they belong to */
@RunWith(GdxTestRunner::class)
class UnitIdTest {
    private val game = TestGame().apply { makeHexagonalMap(3) }
    private val first = game.addUnit("Warrior", game.addCiv(isPlayer = true), game.getTile(0, 0))
    private val second = game.addUnit("Scout", game.addCiv(), game.getTile(1, 1))
    private val third = game.addUnit("Archer", second.civ, game.getTile(2, 2))

    @Test
    fun `units that share an id in a save get their own`() {
        second.id = first.id
        game.gameInfo.ensureUnitIds()
        assertEquals(3, setOf(first.id, second.id, third.id).size)
    }

    @Test
    fun `new units never get an id that is taken`() {
        third.id = first.id + 100 // as in a save that was edited by hand
        game.gameInfo.ensureUnitIds()
        assertTrue(game.gameInfo.getNextUnitId() > third.id)
    }

    @Test
    fun `ids stay as they are otherwise`() {
        val before = listOf(first.id, second.id, third.id)
        game.gameInfo.ensureUnitIds()
        assertEquals(before, listOf(first.id, second.id, third.id))
    }
}
