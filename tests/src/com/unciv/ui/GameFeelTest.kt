package com.unciv.ui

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
    fun anotherGameStartsAfresh() {
        val memory = StatMemory()
        memory.startGame("a")
        memory.changedFrom("Gold", 10)
        memory.startGame("b")
        assertNull(memory.changedFrom("Gold", 500))
    }
}
