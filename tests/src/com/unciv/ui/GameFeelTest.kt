package com.unciv.ui

import org.junit.Assert.assertNotEquals
import com.unciv.ui.screens.worldscreen.ReplayHold
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import com.unciv.UncivGame
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.components.feel.StatMemory
import com.unciv.ui.screens.worldscreen.status.NextTurnProgress
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class GameFeelTest {
    @Test
    fun `the top bar counts within a game, not from the one before a load`() {
        val game = TestGame().apply { makeHexagonalMap(2) }
        val civ = game.addCiv(isPlayer = true)
        val key = StatMemory.keyOf(civ)
        // The next turn is a clone of this one
        assertEquals(game.gameInfo.lineage, game.gameInfo.clone().lineage)
        assertEquals(key, StatMemory.keyOf(civ))
        // Loaded: another game in memory, same id
        game.gameInfo.lineage = Any()
        assertNotEquals(key, StatMemory.keyOf(civ))
    }

    @Test
    fun onlyAChangedStatCountsUp() {
        val memory = StatMemory()
        memory.startGame("a")
        assertNull(memory.changedFrom("Gold", 10))
        assertNull(memory.changedFrom("Gold", 10))
        assertEquals(10, memory.changedFrom("Gold", 25))
    }

    @Test
    fun theTurnButtonNamesNobodyWeHaveNotMet() {
        val game = TestGame()
        val us = game.addCiv(isPlayer = true)
        val them = game.addCiv()
        assertEquals("Unknown civilization", NextTurnProgress.playingName(us, them))
        us.diplomacyFunctions.makeCivilizationsMeet(them)
        assertEquals(them.civName, NextTurnProgress.playingName(us, them))
    }

    @Test
    fun thoseWhoTakeATurnAreCounted() {
        val game = TestGame()
        game.addCiv(isPlayer = true)
        val rome = game.addCiv()
        val cityState = game.addCiv(cityStateType = "Militaristic")
        game.makeHexagonalMap(3)
        for ((index, civ) in listOf(rome, cityState).withIndex()) game.addCity(civ, game.getTile(index * 2 - 1, 0))
        assertEquals("Not the player, who is waiting", listOf(rome, cityState), NextTurnProgress.thinkers(game.gameInfo))

        // With the player in the middle of the order, those after go first, and the count does not start over
        game.gameInfo.currentPlayer = rome.civID
        val late = game.addCiv()
        game.addCity(late, game.getTile(0, 2))
        assertEquals(listOf(cityState, late), NextTurnProgress.thinkers(game.gameInfo).filter { it != rome })
    }

    @Test
    fun theCountNeverPassesItsTotalAndLongReplaysAreWaitedFor() {
        val game = TestGame()
        game.addCiv(isPlayer = true)
        val rome = game.addCiv()
        val gone = game.addCiv()
        game.makeHexagonalMap(3)
        game.addCity(rome, game.getTile(1, 0))
        assertEquals("One who has died is not counted", "1/1", NextTurnProgress.count(game.gameInfo, rome))
        assertNull(NextTurnProgress.count(game.gameInfo, gone))

        val hold = ReplayHold(1000)
        for (step in 0..10) assertTrue("Still getting on after $step s", hold.isHolding(true, step * 900L, step))
        assertFalse("Stuck", hold.isHolding(true, 10 * 900L + 1001, 10))
    }

    @Test
    fun anotherGameStartsAfresh() {
        val memory = StatMemory()
        memory.startGame("a")
        memory.changedFrom("Gold", 10)
        memory.startGame("b")
        assertNull(memory.changedFrom("Gold", 500))
    }
}
