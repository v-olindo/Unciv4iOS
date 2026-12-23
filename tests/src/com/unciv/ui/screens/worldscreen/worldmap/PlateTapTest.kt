package com.unciv.ui.screens.worldscreen.worldmap

import com.unciv.logic.map.HexCoord
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class PlateTapTest {
    private val game = TestGame().apply { makeHexagonalMap(5) }
    private val civ = game.addCiv(isPlayer = true)
    private val city = game.addCity(civ, game.getTile(HexCoord.Zero))
    private val under = game.getTile(HexCoord(1, 1))

    @Test fun aUnitThatCanWalkThereMeansTheTile() {
        val warrior = game.addUnit("Warrior", civ, game.getTile(HexCoord(1, 0)))
        warrior.currentMovement = 2f
        assertTrue(isPlateTapMeantForTile(warrior, under))
    }

    /** Playtest 11: a tap or a drag with one of these selected ended the game */
    @Test fun aircraftAndNukesOverAPlateNeverThrow() {
        for (name in listOf("Bomber", "Jet Fighter", "Atomic Bomb", "Nuclear Missile", "Guided Missile")) {
            if (name !in game.ruleset.units) continue
            val unit = game.addUnit(name, civ, city.getCenterTile())
            for (tile in game.tileMap.values) assertFalse(isPlateTapMeantForTile(unit, tile))
            unit.destroy()
        }
    }
}
