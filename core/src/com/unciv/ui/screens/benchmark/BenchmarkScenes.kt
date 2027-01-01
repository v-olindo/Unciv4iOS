package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.logic.GameStarter
import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.battle.Nuke
import com.unciv.logic.civilization.CivFlags
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PlayerType
import com.unciv.logic.files.UncivFiles
import com.unciv.logic.map.MapParameters
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.tile.Tile
import com.unciv.models.metadata.GameParameters
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.metadata.Player
import com.unciv.models.ruleset.RulesetCache
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.ui.popups.popups
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.ui.screens.overviewscreen.EmpireOverviewScreen
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DShaders
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DView
import com.unciv.ui.screens.worldscreen.worldmap.map3d.StillView
import com.unciv.ui.theme.LeaderAnimations
import com.unciv.ui.theme.PaperVeil
import com.unciv.utils.Concurrency
import com.unciv.utils.DebugUtils
import kotlin.math.abs
import kotlin.math.pow

internal typealias Steps = SequenceScope<Unit>

/**
 *  What [BenchmarkRun] plays. Each `yield` is a frame.
 *
 *  A place on the map is measured in two ways. **Counted** (draw calls, triangles, memory): the camera stands still until everything there is built, and
 *  what moves by itself stands still, so these come out the same however fast the device is. **Timed**: the camera then flies along a path, by the same
 *  distance with each frame, as in a game, with everything that is built on the way.
 */
internal class BenchmarkScenes(private val run: BenchmarkRun, private val game: UncivGame) {
    private val options = run.options
    private fun wants(id: String) = options.scenes.isEmpty() || id in options.scenes

    fun script(): Iterator<Unit> = iterator {
        repeat(2) { yield(Unit) }
        val atRest = ArrayList<Map<String, Double>>()
        for (round in 1..options.rounds) {
            run.round = round
            for (quality in run.qualities) {
                if (EnduranceScene.ID in options.scenes) EnduranceScene(this@BenchmarkScenes, run, game).run { play(quality, options.minutes) }
                shaders(quality)
                early(quality)
                late(quality)
                stress(quality)
            }
            if (options.rounds > 1) atRest(run.qualities.last(), atRest)
            if (LeakScene.ID in options.scenes) LeakScene(this@BenchmarkScenes, run, game).run { play(run.qualities.last()) }
        }
    }

    /** The main menu with nothing left of the games. What there is more of with every round is lost. */
    private suspend fun Steps.atRest(quality: Map3DQuality, before: ArrayList<Map<String, Double>>) {
        val result = run.begin("at-rest", "Main menu after a round", quality)
        toMenu()
        // What this one finds that should be gone is held by something, on iOS perhaps by a thread that is waiting
        System.gc()
        result.facts["games alive at once"] = run.gamesAlive().joinToString().ifEmpty { "none" }
        // Until the threads that worked for them have ended where that matters, and MemoryCare has collected again
        val start = System.nanoTime()
        waitFor(LOAD_SECONDS) { millisSince(start) > REST_MILLIS }
        val state = MemoryState.now().values()
        result.facts["games alive at rest"] = run.gamesAlive().joinToString().ifEmpty { "none" }
        before.add(state)
        for ((name, value) in state) result.facts["$name at rest"] = BenchmarkReport.number(value).toString()
        if (before.size == options.rounds) {
            val leaks = MemoryState.findLeaks(before, Gdx.app.type == Application.ApplicationType.iOS)
            if (leaks.isNotEmpty()) result.error = "Grows with every round, from round ${MemoryState.FIRST_ROUND} on: ${leaks.joinToString("; ")}"
            else if (options.rounds < MemoryState.ROUNDS) result.facts["leaks"] = "not judged, that takes ${MemoryState.ROUNDS} rounds"
        }
        run.end(result)
    }

    /** As a player does it, and then without what the 3D map keeps for the next game */
    suspend fun Steps.toMenu() {
        game.forgetGame()
        Map3DView.releaseScene()
        yield(Unit)
        val menu = game.screen
        waitFor(SETTLE_SECONDS) { menu !is com.unciv.ui.screens.mainmenuscreen.MainMenuScreen || !isPictureMissing(menu.stage.root) }
        // What is freed by the GL thread or the system some frames later
        repeat(QUIET_FRAMES) { yield(Unit) }
    }

    //region Scenes

    /** All of them at once. In the game most are compiled when a map is first shown, and one that the device refuses is found out only then. */
    private suspend fun Steps.shaders(quality: Map3DQuality) {
        if (!wants("shaders")) return
        val result = run.begin("shaders", "Shaders", quality)
        yield(Unit)
        val start = System.nanoTime()
        try {
            var programs = 0
            // Buildings have others with physical materials, which Economy never uses
            for (hasMaterials in if (quality == Map3DQuality.Economy) listOf(false) else listOf(false, true)) {
                val shaders = Map3DShaders(quality == Map3DQuality.Economy, quality == Map3DQuality.Full, hasMaterials)
                try { programs += shaders.compileAll() } finally { shaders.dispose() }
            }
            result.facts["programs"] = programs.toString()
            if (LeaderAnimations.getShader() == null) result.error = "The shader of living portraits does not compile, see the log"
            if (!PaperVeil.isAvailable()) result.error = "The shader of the flat map's veil does not compile, see the log"
        } catch (ex: Throwable) {
            result.error = ex.toString().take(3000)
        }
        result.times["compile"] = millisSince(start)
        run.end(result)
        yield(Unit)
    }

    /** A new game: next to nothing on a map of which little is known */
    private suspend fun Steps.early(quality: Map3DQuality) {
        if (!wants("early")) return
        val result = run.begin("early", "Early game", quality)
        val world = open(result) { load("early-game") }
        if (world != null) {
            val home = centerOf(world)
            count(result, world, "far", home, 0.25f)
            count(result, world, "middle", home, 1f)
            count(result, world, "near", home, 2f)
            fly(result, "pan", world, -6 to 6) { 1f }
            // Nobody touches it: only what moves by itself. What a game does most of the time.
            fly(result, "rest", world, 0 to 0) { 1f }
            select(result, world)
        }
        run.end(result)
    }

    private suspend fun Steps.late(quality: Map3DQuality) {
        val ids = listOf("late-far", "late-middle", "late-near", "late-zoom", "screens", "turn-281", "turn-282", "strike")
        if (ids.none(::wants)) return
        val opening = run.begin("late-open", "Late game, opening", quality)
        val world = open(opening) { load("late-game") }
        if (world != null) {
            count(opening, world, "as opened", null, null)
            opening.facts["civilizations"] = world.gameInfo.civilizations.count { it.isAlive() && !it.isBarbarian }.toString()
        }
        run.end(opening)
        if (world == null) return
        val home = centerOf(world)

        scene("late-far", "Late game, from afar", quality) { result ->
            for (shift in listOf(-20, 0, 20)) count(result, world, "zoom 0.25 at $shift", home, 0.25f, shift)
            for (shift in listOf(-10, 10)) count(result, world, "zoom 0.5 at $shift", home, 0.5f, shift)
            fly(result, "pan", world, -20 to 20) { 0.25f }
        }
        scene("late-middle", "Late game, usual view", quality) { result ->
            for (shift in listOf(-12, -4, 4, 12)) count(result, world, "at $shift", home, 1f, shift)
            fly(result, "pan", world, -12 to 12) { 1f }
            select(result, world)
        }
        scene("late-near", "Late game, close to cities", quality) { result ->
            val cities = world.gameInfo.getCurrentPlayerCivilization().cities.sortedWith(compareByDescending<com.unciv.logic.city.City> { it.population.population }.thenBy { it.name })
            // 2.3 and 2.6: just past where Full and Balanced begin to show buildings with all their details, when most of them are in view
            for (city in cities.take(3)) for (zoom in listOf(2f, 2.3f, 2.6f, 3.5f)) count(result, world, "${city.name}, zoom $zoom", city.getCenterTile(), zoom)
            fly(result, "pan", world, -2 to 2) { 3.5f }
        }
        scene("late-zoom", "Late game, zooming", quality) { result ->
            for (zoom in listOf(0.33f, 0.45f, 0.59f, 0.61f, 0.8f, 1.4f)) count(result, world, "zoom $zoom", home, zoom)
            // From the farthest to the nearest and back, each frame by the same factor
            fly(result, "zoom", world, 0 to 0) { 0.25f * (3.5f / 0.25f).pow(1 - abs(1 - 2 * it)) }
        }
        scene("screens", "Screens", quality) { screens(it, world) }

        var current: WorldScreen? = world
        if (wants("turn-281") || wants("turn-282"))
        for (turn in listOf(281, 282)) {
            val before = current ?: return
            val result = run.begin("turn-$turn", "End of turn $turn", quality)
            current = endTurn(result, before, home.position, hasStrike = turn == 282)
            if (current == null && result.error == null) result.error = "The turn did not end"
            run.end(result)
        }
        current?.let { last -> scene("strike", "Nuclear strike", quality) { strike(it, last) } }
    }

    /** The largest map and as many players as a player can ask for, everything in sight */
    private suspend fun Steps.stress(quality: Map3DQuality) {
        if (!wants("stress")) return
        val result = run.begin("stress", "Largest new game", quality)
        val world = open(result, isAllVisible = true) { newHugeGame() }
        if (world != null) {
            result.facts["civilizations"] = world.gameInfo.civilizations.count { it.isAlive() && !it.isBarbarian }.toString()
            result.facts["tiles"] = world.gameInfo.tileMap.values.size.toString()
            // The middle of the map. The start of the player differs from run to run, see newHugeGame
            val middle = world.gameInfo.tileMap[0, 0]
            for (shift in listOf(-20, 0, 20)) count(result, world, "zoom 0.25 at $shift", middle, 0.25f, shift)
            count(result, world, "zoom 1", middle, 1f)
            fly(result, "pan", world, -20 to 20, middle) { 0.25f }
        }
        run.end(result)
        DebugUtils.VISIBLE_MAP = false
    }

    private suspend fun Steps.scene(id: String, label: String, quality: Map3DQuality, play: suspend Steps.(SceneResult) -> Unit) {
        if (!wants(id)) return
        val result = run.begin(id, label, quality)
        yield(Unit)
        play(result)
        run.end(result)
    }

    //endregion
    //region Games

    fun load(name: String): GameInfo {
        val text = Gdx.files.internal("benchmark/$name.save").readString(Charsets.UTF_8.name())
        return UncivFiles.gameInfoFromString(text)
    }

    /**
     *  The land comes from the seed. What the generator puts on it and who starts where is drawn at random in many places of upstream code, so two
     *  such games differ in details.
     */
    private fun newHugeGame(): GameInfo {
        val nations = RulesetCache[com.unciv.models.metadata.BaseRuleset.Civ_V_GnK.fullName]!!.nations.values
            .filter { !it.hasUnique(UniqueType.WillNotBeChosenForNewGames) }
        val majors = nations.filter { it.isMajorCiv }.map { it.name }.sorted()
        val parameters = GameParameters().apply {
            players = ArrayList(majors.mapIndexed { i, name -> Player(name, if (i == 0) PlayerType.Human else PlayerType.AI) })
            numberOfCityStates = nations.count { it.isCityState }
            noBarbarians = true
        }
        val map = MapParameters().apply { mapSize = MapSize.Huge; seed = 4711 }
        return GameStarter.startNewGame(GameSetupInfo(parameters, map), isRemembered = false)
    }

    /** Filled on another thread */
    private class Opening {
        @Volatile var made = 0L
        @Volatile var info: GameInfo? = null
        @Volatile var failure: Throwable? = null
    }

    /** Opens a game in a scene without anything left from the one before, and waits until all in view is built. @return `null` if that did not work */
    suspend fun Steps.open(result: SceneResult, isAllVisible: Boolean = false, keepsScene: Boolean = false, make: () -> GameInfo): WorldScreen? {
        if (!keepsScene) Map3DView.releaseScene()
        val start = System.nanoTime()
        val opening = Opening()
        Concurrency.run("Benchmark") {
            try {
                val gameInfo = make()
                opening.made = System.nanoTime()
                gameInfo.gameId = BenchmarkRun.GAME_ID
                gameInfo.achievements = null
                for (civ in gameInfo.civilizations) {
                    civ.popupAlerts.clear()
                    civ.tradeRequests.clear()
                }
                DebugUtils.VISIBLE_MAP = isAllVisible
                run.noteGame(result.id, gameInfo)
                opening.info = gameInfo
                game.loadGame(gameInfo)
            } catch (ex: Throwable) {
                opening.failure = ex
            }
        }
        val isOpen = waitFor(LOAD_SECONDS) { opening.failure != null || worldOf(opening.info) != null }
        opening.failure?.let {
            result.error = "$it at ${it.stackTrace.firstOrNull()}"
            return null
        }
        result.times["makeGame"] = (opening.made - start) / 1e6f
        result.times["screenAfterTap"] = millisSince(start)
        val world = worldOf(opening.info)
        if (!isOpen || world == null) {
            result.error = "The game did not open within $LOAD_SECONDS seconds"
            return null
        }
        if (!waitFor(LOAD_SECONDS) { mapOf(world, result) == null || !mapOf(world, result)!!.isOpening }) result.warnings.add("No picture within $LOAD_SECONDS seconds")
        result.times["pictureAfterTap"] = millisSince(start)
        settle(result, world)
        result.times["completeAfterTap"] = millisSince(start)
        return if (result.error == null) world else null
    }

    private fun worldOf(info: GameInfo?) = game.worldScreen?.takeIf { info != null && it.gameInfo === info && game.screen === it }

    private fun mapOf(world: WorldScreen, result: SceneResult): Map3DView? {
        val map = world.mapHolder.map3d
        if (map == null && result.error == null) result.error = "The flat map is shown instead of the 3D map: ${Map3DView.lastFailure?.take(1500)}"
        return map
    }

    //endregion
    //region Map

    internal fun centerOf(world: WorldScreen): Tile {
        val civ = world.gameInfo.getCurrentPlayerCivilization()
        return civ.getCapital()?.getCenterTile() ?: civ.units.getCivUnits().first().getTile()
    }

    /** Moves the middle of the view to [shift] tiles east of a tile, which may be a part of one. @param zoom `null`: as it is */
    internal fun look(world: WorldScreen, from: Tile, shift: Float, zoom: Float) {
        val map = world.mapHolder.map3d ?: return
        val holder = world.mapHolder
        holder.zoom(zoom)
        val tiles = from.tileMap
        // Two steps of one column each are one tile down and one up, so that it goes straight east. Not beyond the edge.
        var west = from
        var steps = 0
        while (steps < abs(shift).toInt() / 2 + 1) {
            val next = tiles.getIfTileExistsOrNull(west.position.x - (if (shift < 0) -1 else 1), west.position.y + (if (shift < 0) -1 else 1)) ?: break
            west = next
            steps++
        }
        val start = map.mapPosition(world.selectedGameView.getTile(from))
        val end = map.mapPosition(world.selectedGameView.getTile(west))
        if (steps > 0) start.lerp(end, (abs(shift) / 2 / steps).coerceAtMost(1f))
        holder.scrollTo(start.x, holder.maxY - start.y, true)
    }

    private suspend fun Steps.waitFor(seconds: Int, isDone: () -> Boolean): Boolean {
        val start = System.nanoTime()
        while (!isDone()) {
            if (System.nanoTime() - start > seconds * 1_000_000_000L) return false
            yield(Unit)
        }
        return true
    }

    /** What would cover the map, or keep a replay waiting */
    internal fun tidy(world: WorldScreen) {
        val popups = world.popups.toList()
        for (popup in popups) popup.close()
        val isCovered = game.worldScreen === world && game.screen !== world && game.screen !is com.unciv.ui.screens.LoadingScreen
        // Whatever only goes away unanswered is back with the next frame, and the world screen updates itself in every one
        if (run.isNatural && (isCovered || popups.isNotEmpty())) answer(world.gameInfo)
        if (isCovered) game.popScreen()
    }

    /** As a player would who reads none of it: no to all offers, and on with the game */
    private fun answer(gameInfo: GameInfo) {
        val civ = gameInfo.getCurrentPlayerCivilization()
        for (request in civ.tradeRequests.toList()) request.decline(civ)
        civ.tradeRequests.clear()
        civ.popupAlerts.clear()
        civ.greatPeople.freeGreatPeople = 0
        // What the button of the screen with the votes does
        if (civ.shouldShowDiplomaticVotingResults()) civ.addFlag(CivFlags.ShowDiplomaticVotingResults.name, -1)
        // Somebody may have won
        gameInfo.oneMoreTurnMode = true
    }

    /** Waits until everything in view is built */
    private suspend fun Steps.settle(result: SceneResult, world: WorldScreen) {
        var still = 0
        val isSettled = waitFor(SETTLE_SECONDS) {
            tidy(world)
            val map = mapOf(world, result)
            still = if (map?.isAtRest != false && !world.shouldUpdate && !world.mapHolder.isScrolling()) still + 1 else 0
            still > SETTLED_FRAMES
        }
        if (!isSettled) result.warnings.add("Not all was built after $SETTLE_SECONDS seconds: ${listOfNotNull(
            mapOf(world, result)?.whatGoesOn?.ifEmpty { null }, if (world.shouldUpdate) "the world screen wants an update" else null, if (world.mapHolder.isScrolling()) "the map is scrolling" else null
        ).joinToString()}")
    }

    /** @param at `null`: where the view is */
    private suspend fun Steps.count(result: SceneResult, world: WorldScreen, place: String, at: Tile?, zoom: Float?, shift: Int = 0) {
        if (result.error != null) return
        val fps = game.settings.map3dAmbientFps
        // Or it would depend on the moment what is in view of all that moves by itself
        game.settings.map3dAmbientFps = 0
        if (at != null) look(world, at, shift.toFloat(), zoom!!)
        yield(Unit)
        settle(result, world)
        // In Full the shadows are only drawn again when something has moved. Whether that falls into the frames that are counted would be luck.
        world.mapHolder.map3d?.redrawShadows()
        countFrames(result, place)
        world.mapHolder.map3d?.let {
            result.atMost(Metric.MeshMegabytes, BenchmarkRun.megabytes(it.meshBytes), place)
            // Those of the screen's size are left out, as they are no property of the game. They are in the facts.
            result.atMost(Metric.TextureMegabytes, BenchmarkRun.megabytes(it.textureBytes - it.screenBufferBytes), place)
            result.facts["screenBufferMB"] = BenchmarkRun.megabytes(it.screenBufferBytes).toString()
            result.facts["at $place"] = "${run.counts.drawCalls} calls, ${run.counts.triangles} triangles, ${run.counts.glCalls} GL calls; " + it.stats.describe()
        }
        game.settings.map3dAmbientFps = fps
    }

    private suspend fun Steps.countFrames(result: SceneResult, place: String) {
        run.isCounting = true
        repeat(COUNTED_FRAMES) {
            yield(Unit)
            result.atMost(Metric.DrawCalls, run.counts.drawCalls.toDouble(), place)
            result.atMost(Metric.Triangles, run.counts.triangles.toDouble(), place)
            result.atMost(Metric.ShaderSwitches, run.counts.shaderSwitches.toDouble(), place)
            result.atMost(Metric.TextureBindings, run.counts.textureBindings.toDouble(), place)
        }
        run.isCounting = false
    }

    /** Takes the time of the frames along a path. @param shifts From where to where, in tiles east of [from] */
    private suspend fun Steps.fly(result: SceneResult, name: String, world: WorldScreen, shifts: Pair<Int, Int>, from: Tile = centerOf(world), zoomAt: (Float) -> Float) {
        if (result.error != null) return
        fun goTo(progress: Float) = look(world, from, shifts.first + (shifts.second - shifts.first) * progress, zoomAt(progress))
        goTo(0f)
        yield(Unit)
        settle(result, world)
        val times = FrameTimes()
        result.frames[name] = times
        run.recorder = times
        for (i in 0 until options.frames) {
            goTo(i / (options.frames - 1f))
            yield(Unit)
            tidy(world)
        }
        run.recorder = null
        // The same way again at the speed of the game
        goTo(0f)
        settle(result, world)
        val free = FrameTimes()
        result.frames["$name-free"] = free
        run.isFree = true
        run.recorder = free
        for (i in 0 until options.frames) {
            goTo(i / (options.frames - 1f))
            yield(Unit)
            tidy(world)
        }
        run.recorder = null
        run.isFree = false
    }

    /** What a tap on a unit costs ("select"), and what follows whenever something in the game has changed, such as after each move ("change"):
     *  the frame in which the world screen catches up. Each has two frames to settle, which are not in it. */
    private suspend fun Steps.select(result: SceneResult, world: WorldScreen) {
        selectWith(result, world, "select") { world.selectionChanged() }
        selectWith(result, world, "change") { world.shouldUpdate = true }
    }

    private suspend fun Steps.selectWith(result: SceneResult, world: WorldScreen, name: String, askForUpdate: () -> Unit) {
        if (result.error != null) return
        look(world, centerOf(world), 0f, 1f)
        settle(result, world)
        val units = world.gameInfo.getCurrentPlayerCivilization().units.getCivUnits().toList().sortedBy { it.id }.take(12)
        val times = FrameTimes()
        for (i in 0 until options.frames.coerceAtMost(200)) {
            run.recorder = null
            repeat(2) { yield(Unit) }
            world.bottomUnitTable.selectUnit(world.selectedGameView.getMapUnitView(units[i % units.size]))
            askForUpdate()
            run.recorder = times
            yield(Unit)
            tidy(world)
        }
        run.recorder = null
        result.frames[name] = times
    }

    //endregion
    //region Screens

    private suspend fun Steps.screens(result: SceneResult, world: WorldScreen) {
        val civ = world.gameInfo.getCurrentPlayerCivilization()
        val view = world.selectedGameView
        look(world, centerOf(world), 0f, 1f)
        settle(result, world)
        val other = civ.getKnownCivs().filter { it.isMajorCiv() && it.isAlive() }.minByOrNull { it.civID }
        // The first time some of what is needed is loaded, and stays. The last time is for counting, which takes time itself.
        for (time in listOf("first", "again", COUNTED)) {
            show(result, world, "city", time) { CityScreen(view.getCityView(civ.getCapital()!!)) }
            show(result, world, "overview", time) { EmpireOverviewScreen(view.civView) }
            show(result, world, "techTree", time) { TechTreeScreen.create(civ) }
            show(result, world, "diplomacy", time) { DiplomacyScreen(view.civView) }
            if (other != null) show(result, world, "leader", time) { DiplomacyScreen(view.civView, view.getForeignCivView(other)) }
        }
    }

    suspend fun Steps.show(result: SceneResult, world: WorldScreen, name: String, time: String, create: () -> BaseScreen) {
        val isCounted = time == COUNTED
        var building = 0f
        var screen: BaseScreen? = null
        game.pushScreen {
            val start = System.nanoTime()
            create().also { screen = it; building = millisSince(start) }
        }
        if (!waitFor(LOAD_SECONDS) { screen != null && game.screen === screen }) {
            result.error = "$name did not open"
            return
        }
        run.isCounting = isCounted
        yield(Unit) // draws it
        if (!isCounted) result.times["$name $time"] = building + run.lastWork
        var last = run.counts
        var heaviest = last
        var same = 0
        val isSettled = waitFor(SETTLE_SECONDS) {
            val now = run.counts
            if (now.triangles > heaviest.triangles) heaviest = now
            // The 3D picture of a city is drawn once, into a buffer, and may take its time without anything else changing
            same = if (now.drawCalls == last.drawCalls && !isPictureMissing(screen!!.stage.root)) same + 1 else 0
            last = now
            same > SETTLED_FRAMES
        }
        if (!isSettled) result.warnings.add("$name was not at rest after $SETTLE_SECONDS seconds")
        if (isCounted) {
            countFrames(result, name)
            result.facts["at $name"] = "${run.counts.drawCalls} calls, ${run.counts.triangles} triangles"
            // What it took once to get there. No budget: it is work for one frame.
            result.facts["heaviest frame opening $name"] = "${heaviest.drawCalls} calls, ${heaviest.triangles} triangles"
        }
        game.popScreen()
        waitFor(LOAD_SECONDS) { game.screen === world }
        yield(Unit)
        if (!isCounted) result.times["$name closed $time"] = run.lastWork
    }

    private fun isPictureMissing(actor: Actor): Boolean = actor.isVisible &&
        (actor is StillView && !actor.isDone || actor is Group && actor.children.any(::isPictureMissing))

    //endregion
    //region Turns

    /** By the player, and nothing changes in the game */
    private suspend fun Steps.strike(result: SceneResult, world: WorldScreen) {
        val gameInfo = world.gameInfo
        val civ = gameInfo.getCurrentPlayerCivilization()
        val target = strikeTarget(civ)
        val weapon = gameInfo.tileMap.placeUnitNearTile(centerOf(world).position, NUKE, civ)
        if (target == null || weapon == null) {
            result.error = "There is no city or no missile for a strike"
            return
        }
        look(world, target, 0f, 1f)
        yield(Unit)
        settle(result, world)
        val view = world.selectedGameView
        val map = mapOf(world, result) ?: return
        val times = FrameTimes()
        result.frames["strike"] = times
        run.recorder = times
        map.showNuke(view.getForeignMapUnitView(weapon), view.getTile(target), 2)
        var hasGoneOff = false
        while (map.isBlasting && times.count < MOST_REPLAY_FRAMES) {
            yield(Unit)
            tidy(world)
            if (map.isBlasting && !map.isBombInFlight) hasGoneOff = true
        }
        run.recorder = null
        if (!hasGoneOff && result.error == null) result.error = "The strike was not shown"
        weapon.destroy(true)
        world.shouldUpdate = true
        count(result, world, "after the strike", target, 1f)
    }

    /** By the first enemy there is, on the same city as in [strike]. As if it had been the last move of the computers' turn. */
    private fun strikePlayer(gameInfo: GameInfo): Boolean {
        gameInfo.gameParameters.nuclearWeaponsEnabled = true
        val civ = gameInfo.getCurrentPlayerCivilization()
        val enemy = gameInfo.civilizations.filter { it.isMajorCiv() && it.isAlive() && it.isAtWarWith(civ) && it.getCapital() != null }.minByOrNull { it.civName } ?: return false
        val target = strikeTarget(civ) ?: return false
        val weapon = gameInfo.tileMap.placeUnitNearTile(enemy.getCapital()!!.location, NUKE, enemy) ?: return false
        Nuke.NUKE(MapUnitCombatant(weapon), target)
        return true
    }

    private fun strikeTarget(civ: Civilization) = civ.cities.filter { !it.isCapital() }.minByOrNull { it.name }?.getCenterTile()

    private fun countNukes(gameInfo: GameInfo) = gameInfo.civilizations.sumOf { civ -> civ.units.getCivUnits().count { it.isNuclearWeapon() } }

    /** The computers' turn, then what they did is played back. @return the screen of the new turn */
    internal suspend fun Steps.endTurn(result: SceneResult, old: WorldScreen, home: com.unciv.logic.map.HexCoord, hasStrike: Boolean): WorldScreen? {
        look(old, centerOf(old), 0f, 1f)
        yield(Unit)
        settle(result, old)
        val oldGame = old.gameInfo
        if (hasStrike) {
            // What the computer players do with theirs is not the same on every platform. So they have none and build none, and one strike always comes.
            oldGame.gameParameters.nuclearWeaponsEnabled = false
            for (civ in oldGame.civilizations) for (unit in civ.units.getCivUnits().filter { it.isNuclearWeapon() }.toList()) unit.destroy()
            run.afterTurn = { newGame -> if (!strikePlayer(newGame)) result.error = "There is no enemy or no city for a strike" }
        }
        result.facts["nuclearWeaponsBefore"] = countNukes(oldGame).toString()
        val waiting = FrameTimes()
        val start = System.nanoTime()
        old.nextTurn()
        run.recorder = waiting
        waitFor(TURN_SECONDS) { game.gameInfo !== oldGame }
        run.afterTurn = null
        run.recorder = null
        result.times["computersTurn"] = millisSince(start)
        result.frames["whileWaiting"] = waiting
        if (!waitFor(LOAD_SECONDS) { worldOf(game.gameInfo) != null }) return null
        result.times["screenAfterTap"] = millisSince(start)
        val world = worldOf(game.gameInfo)!!
        if (world === old) return null
        result.facts["turn"] = world.gameInfo.turns.toString()
        run.noteGame(result.id, world.gameInfo)

        val replay = FrameTimes()
        var fights = 0
        var strikes = 0
        var lastToCome = 0
        var isCutShort = false
        var wasFighting = false
        var wasBlasting = false
        var quiet = 0
        run.recorder = replay
        val begun = System.nanoTime()
        // At the pace of a game it takes its time, however many frames that is
        fun isTooLong() = if (run.isNatural) millisSince(begun) > MOST_REPLAY_MILLIS else replay.count >= MOST_REPLAY_FRAMES
        while (quiet < QUIET_FRAMES && !isTooLong()) {
            yield(Unit)
            tidy(world)
            val map = mapOf(world, result) ?: break
            if (replay.count == options.replayFrames && map.skipReplay()) isCutShort = true
            // One may follow the other without a pause
            val toCome = map.replayStep % 256 / 4
            if (map.isFightShown && (!wasFighting || toCome < lastToCome)) fights++
            lastToCome = toCome
            if (map.isBlasting && !wasBlasting) strikes++
            wasFighting = map.isFightShown
            wasBlasting = map.isBlasting
            quiet = if (map.isReplaying || map.hasUnseenReplay || !map.isBuilt || world.shouldUpdate) 0 else quiet + 1
        }
        run.recorder = null
        result.frames["replay"] = replay
        result.facts["fightsShown"] = fights.toString()
        result.facts["strikesShown"] = strikes.toString()
        if (isCutShort) result.facts["replay"] = "skipped after ${options.replayFrames} frames, as asked"
        // To tell "the computer players did not do it" from "it was not shown"
        world.mapHolder.map3d?.let {
            result.facts["fightsSeen"] = it.fightsTaken.toString()
            result.facts["strikesSeen"] = it.strikesTaken.toString()
            if (hasStrike && it.strikesTaken != 1) result.error = result.error ?: "There should be one nuclear strike, and there were ${it.strikesTaken}"
            if (it.strikesTaken > 0 && strikes == 0 && !isCutShort) result.error = result.error ?: "A nuclear strike the player saw was not played back"
        }
        result.facts["nuclearWeaponsAfter"] = countNukes(world.gameInfo).toString()
        result.facts["units"] = world.gameInfo.civilizations.sumOf { it.units.getCivUnits().count() }.toString()
        if (isTooLong()) result.warnings.add("The replay was still going on after ${replay.count} frames")
        if (!run.isNatural) count(result, world, "after the replay", world.gameInfo.tileMap[home], 1f)
        return world
    }

    //endregion

    private fun millisSince(start: Long) = (System.nanoTime() - start) / 1e6f

    private companion object {
        const val SETTLED_FRAMES = 3
        const val COUNTED_FRAMES = 3
        const val COUNTED = "counted"
        /** Without a fight, before a turn counts as shown: there are pauses between fights */
        const val QUIET_FRAMES = 15
        const val REST_MILLIS = 5000f
        const val NUKE = "Nuclear Missile"
        const val MOST_REPLAY_FRAMES = 1500
        private const val MOST_REPLAY_MILLIS = 60_000
        const val LOAD_SECONDS = 180
        const val SETTLE_SECONDS = 60
        const val TURN_SECONDS = 600
    }
}
