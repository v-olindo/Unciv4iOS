package com.unciv.logic.city

import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class IdleCityTest {
    private val testGame = TestGame().apply { makeHexagonalMap(3) }
    private val civ = testGame.addCiv(isPlayer = true)
    private val constructions = testGame.addCity(civ, testGame.getTile(0, 0)).cityConstructions

    @Test
    fun `an emptied queue is worth a warning, choosing to build nothing is not`() {
        constructions.constructionQueue.clear()
        constructions.addToQueue(testGame.ruleset.buildings["Monument"]!!)
        constructions.removeFromQueue(0, false)
        assertTrue(constructions.isLeftIdle())

        constructions.addToQueue(PerpetualConstruction.Idle)
        assertFalse(constructions.isLeftIdle())
    }
}
