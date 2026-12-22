package com.unciv.ui

import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.UnavailableReason
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class UnavailableReasonTest {
    private val testGame = TestGame()
    private lateinit var us: Civilization
    private lateinit var them: Civilization

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(5)
        us = testGame.addCiv()
        them = testGame.addCiv()
        us.diplomacyFunctions.makeCivilizationsMeet(them)
    }

    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    private fun tile(x: Int) = testGame.getTile(x, 0)

    @Test
    fun attackReasons() {
        val warrior = testGame.addUnit("Warrior", us, tile(0))
        testGame.addUnit("Warrior", them, tile(3))
        assertEquals("You are not at war with [${them.civName}]", UnavailableReason.forAttack(warrior, tile(3)))

        us.getDiplomacyManager(them)!!.declareWar()
        us.viewableTiles = us.viewableTiles + tile(3) // only a visible enemy can be tapped
        assertEquals("Out of range", UnavailableReason.forAttack(warrior, tile(3)))

        warrior.currentMovement = 0f
        assertEquals("No movement left", UnavailableReason.forAttack(warrior, tile(3)))

        warrior.attacksThisTurn = 1
        assertEquals("Already attacked", UnavailableReason.forAttack(warrior, tile(3)))
    }

    @Test
    fun bombardReasons() {
        val city = testGame.addCity(us, tile(0))
        testGame.addUnit("Warrior", them, tile(4))
        us.getDiplomacyManager(them)!!.declareWar()
        assertEquals("Out of range", UnavailableReason.forBombard(city, tile(4)))

        city.attackedThisTurn = true
        assertEquals("Already attacked", UnavailableReason.forBombard(city, tile(4)))
    }
}
