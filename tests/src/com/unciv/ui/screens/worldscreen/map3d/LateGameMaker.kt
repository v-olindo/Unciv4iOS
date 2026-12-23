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
import com.unciv.models.metadata.GameSettings
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.metadata.Player
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.audio.MusicController
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import kotlin.math.min

/**
 *  Not a test: the computer plays a whole game on a Huge map against itself, for looking at the 3D map as it is late in a real one.
 *
 *  `LATE_GAME_OUT=/tmp/late LATE_GAME_TURNS=200,300,400 ./gradlew :tests:test --tests '*LateGameMaker*'` writes /tmp/late-200 and so on;
 *  give one of them to scripts/map3d-camera.sh in place of a showcase. Takes some minutes. LATE_GAME_CIVS: how many, default 20.
 */
@RunWith(GdxTestRunner::class)
class LateGameMaker {
    @Test
    fun play() {
        val out = System.getenv("LATE_GAME_OUT")
        assumeTrue(out != null)
        UncivGame.Current = UncivGame().apply {
            files = UncivFiles(com.badlogic.gdx.Gdx.files)
        }
        UncivGame.Current.settings = GameSettings().apply { showTutorials = false; turnsBetweenAutosaves = 10000 }
        // It wants the settings to be there
        UncivGame.Current.musicController = MusicController()
        RulesetCache.loadRulesets(noMods = true)
        val ruleset = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!
        val nations = ruleset.nations.values.filter { it.isMajorCiv }.shuffled(kotlin.random.Random(7)).take(System.getenv("LATE_GAME_CIVS")?.toInt() ?: 20)
        val game = GameStarter.startNewGame(GameSetupInfo(GameParameters().apply {
            difficulty = "Emperor"
            numberOfCityStates = 24
            players = ArrayList(nations.map { Player(it) } + Player(Constants.spectator, PlayerType.Human))
        }, MapParameters().apply {
            mapSize = MapSize.Huge
            type = "Perlin"
            seed = 7
        }))
        // Nobody wins, or it would be over too soon
        game.gameParameters.victoryTypes = ArrayList()
        UncivGame.Current.gameInfo = game
        for (turn in System.getenv("LATE_GAME_TURNS").split(',').map { it.toInt() }) {
            while (game.turns < turn) {
                game.simulateUntilWin = true
                game.simulateMaxTurns = min(turn, game.turns + 10)
                game.nextTurn()
                println("Turn ${game.turns}: ${game.getCities().count()} cities")
            }
            File("$out-$turn").writeText(UncivFiles.gameInfoToString(game))
        }
    }
}
