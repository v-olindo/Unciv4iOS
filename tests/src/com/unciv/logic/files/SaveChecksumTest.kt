package com.unciv.logic.files

import com.unciv.UncivGame
import com.unciv.json.json
import com.unciv.logic.GameInfo
import com.unciv.logic.map.MapParameters
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Json leaves out what equals the default. Where the default is the current time, that depended on the millisecond. */
@RunWith(BaseTestRunner::class)
class SaveChecksumTest {
    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    @Test
    fun clockValuesAreAlwaysSaved() {
        repeat(200) {
            // Enough tries to hit the same millisecond many times
            val seed = MapParameters().apply { seed = System.currentTimeMillis() }
            assertTrue("seed, try $it", "seed" in json().toJson(seed))
            val game = GameInfo().apply { currentTurnStartTime = System.currentTimeMillis() }
            assertTrue("currentTurnStartTime, try $it", "currentTurnStartTime" in json().toJson(game))
        }
    }

    @Test
    fun checksumFitsAGameMadeInThisMillisecond() {
        val testGame = TestGame()
        val player = testGame.addCiv(testGame.ruleset.nations.getValue("Rome"), isPlayer = true)
        val game = testGame.gameInfo.apply { currentPlayer = player.civID }
        repeat(100) {
            game.tileMap.mapParameters.seed = System.currentTimeMillis()
            game.currentTurnStartTime = System.currentTimeMillis()
            val saved = UncivFiles.gameInfoToString(game, forceZip = true, updateChecksum = true)
            val loaded = UncivFiles.gameInfoFromString(saved, validateChecksumBeforeMigrations = true)
            assertEquals(game.tileMap.mapParameters.seed, loaded.tileMap.mapParameters.seed)
            assertEquals(game.currentTurnStartTime, loaded.currentTurnStartTime)
        }
    }

    @Test
    fun missingClockValuesStillBecomeNow() {
        val before = System.currentTimeMillis()
        assertTrue(json().fromJson(MapParameters::class.java, "{}").seed >= before)
        assertTrue(json().fromJson(GameInfo::class.java, "{}").currentTurnStartTime >= before)
    }
}
