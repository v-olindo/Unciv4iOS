package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.GameStarter
import com.unciv.logic.civilization.PlayerType
import com.unciv.logic.files.UncivFiles
import com.unciv.logic.map.MapParameters
import com.unciv.logic.map.MapSize
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.metadata.GameParameters
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.metadata.Player
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 *  No test: plays a Huge map without people and writes the save, for measuring how the 3D map copes with a late game. Skipped unless asked for:
 *  environment variables HUGE_OUT (where to), HUGE_TURNS (151), HUGE_CIVS (20). Takes several minutes.
 */
@RunWith(GdxTestRunner::class)
class HugeSaveMaker {
    @Test
    fun make() {
        val out = System.getenv("HUGE_OUT")
        assumeTrue(out != null)
        fun number(name: String, usual: Int) = System.getenv(name)?.toInt() ?: usual
        UncivGame.Current = UncivGame()
        UncivGame.Current.settings = com.unciv.models.metadata.GameSettings().apply { turnsBetweenAutosaves = 10000 }
        UncivGame.Current.files = UncivFiles(com.badlogic.gdx.Gdx.files)
        RulesetCache.loadRulesets(noMods = true)
        val parameters = GameParameters().apply {
            numberOfCityStates = 24
            noBarbarians = true
            baseRuleset = BaseRuleset.Civ_V_GnK.fullName
            players = ArrayList((1..number("HUGE_CIVS", 20)).map { Player(Constants.random) } + Player(Constants.spectator, PlayerType.Human))
        }
        val map = MapParameters().apply { mapSize = MapSize.Huge; seed = 4711 }
        val game = GameStarter.startNewGame(GameSetupInfo(parameters, map))
        UncivGame.Current.gameInfo = game
        game.simulateUntilWin = true
        game.simulateMaxTurns = number("HUGE_TURNS", 151) // every tenth turn would ask for music
        game.nextTurn()
        // It stopped at one of the others
        game.civilizations.first { it.isSpectator() }.let {
            game.currentPlayer = it.civID
            game.currentPlayerCiv = it
        }
        val cities = game.civilizations.sumOf { it.cities.size }
        println("HUGE turn ${game.turns}, ${game.civilizations.count { it.isMajorCiv() && it.isAlive() }} civs, $cities cities")
        File(out!!).writeText(UncivFiles.gameInfoToString(game, forceZip = false))
    }
}
