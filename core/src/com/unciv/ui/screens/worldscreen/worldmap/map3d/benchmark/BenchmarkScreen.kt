package com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.utils.Timer
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.onClick
import com.unciv.ui.popups.Popup
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.popups.popups
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.moments.MomentSetting
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DeviceNeeds
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Fight3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DView
import com.unciv.ui.screens.benchmark.GpuClock
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DrawStages
import com.unciv.utils.Concurrency
import com.unciv.utils.FramePacing
import com.unciv.utils.Log
import com.unciv.utils.launchOnGLThread
import com.unciv.utils.withGLContext
import kotlin.math.min
import kotlin.math.roundToInt

/**
 *  Flies over a [BenchmarkWorld] in every quality and shows how long the frames took.
 *
 *  It draws a real [WorldScreen], user interface included, and takes the time around it in two ways. First as in a game, where processor and GPU work side by side:
 *  that is how fast it is, up to the rate of the screen. Then with `glFinish` around each frame, so that one waits for the other: that tells how much there is
 *  to do for both together, even where the screen is the limit. At the end it leaves out one part of the picture after another, see [DrawStages].
 */
internal class BenchmarkScreen private constructor(
    private val world: BenchmarkWorld,
    private val worldScreen: WorldScreen,
    private val before: Before
) : BaseScreen() {

    /** What to go back to afterwards */
    private class Before(private val game: UncivGame) {
        val gameInfo = game.gameInfo
        private val isInMenu = game.screen !is WorldScreen
        private val mapHolder = game.worldScreen?.mapHolder
        private val zoom = mapHolder?.scaleX
        private val scrollX = mapHolder?.scrollX
        private val scrollY = mapHolder?.scrollY

        private val settings = game.settings
        private val map3d = settings.map3d
        private val quality = settings.map3dQuality
        private val ambientFps = settings.map3dAmbientFps
        private val showTutorials = settings.showTutorials
        private val rewardMoments = settings.rewardMoments
        private val tutorialTasks = settings.tutorialTasksCompleted.toList()
        private var areSettingsChanged = false

        fun changeSettings() {
            areSettingsChanged = true
            // It tries what may well be too much. That must not count against 3D in the player's own game.
            Map3DView.guard.isSuspended = true
            settings.map3d = true
            settings.map3dQuality = BenchmarkResults.ORDER.first()
            settings.map3dAmbientFps = AMBIENT_FPS
            settings.showTutorials = false
            settings.rewardMoments = MomentSetting.Off
            // The world screen would find one here, and save the settings as they are now
            settings.tutorialTasksCompleted.add("Create a trade route")
        }

        fun restoreSettings() {
            if (!areSettingsChanged) return
            areSettingsChanged = false
            Map3DView.guard.isSuspended = false
            settings.map3d = map3d
            settings.map3dQuality = quality
            settings.map3dAmbientFps = ambientFps
            settings.showTutorials = showTutorials
            settings.rewardMoments = rewardMoments
            settings.tutorialTasksCompleted.clear()
            settings.tutorialTasksCompleted.addAll(tutorialTasks)
            Gdx.graphics.isContinuousRendering = settings.continuousRendering
            settings.save()
        }

        fun use(quality: Map3DQuality) {
            settings.map3dQuality = quality
            settings.map3d = true
            settings.save()
        }

        fun goBack() {
            restoreSettings()
            // What it kept of the test world is not needed any more, and a quality that failed does not mean that all do
            Map3DView.releaseScene()
            val gameInfo = gameInfo
            if (gameInfo == null) {
                // Not while a button of this screen is still handling the tap
                Concurrency.runOnGLThread { game.forgetGame() }
                return
            }
            Concurrency.run("Leave benchmark") {
                val screen = game.loadGame(gameInfo)
                withGLContext {
                    if (zoom != null) screen.mapHolder.zoom(zoom)
                    if (scrollX != null && scrollY != null) screen.mapHolder.scrollTo(scrollX, scrollY, true)
                    if (isInMenu) game.goToMainMenu()
                }
            }
        }
    }

    private val mapHolder = worldScreen.mapHolder
    private val map3d: Map3DView? = mapHolder.map3d
    private val status = "".toLabel()
    private val panel = Table()
    private val screenWidth = Gdx.graphics.width
    private val screenHeight = Gdx.graphics.height

    private val parts = BenchmarkResults.ORDER.flatMap { quality -> BenchmarkView.entries.map { BenchmarkMeasurement(quality, it) } }.toMutableList()
    private val memoryBytes = HashMap<Map3DQuality, Long>()
    private var part = -1
    /** Going to all places of the part, so that everything is built before the clock starts */
    private var isWarmingUp = true
    /** The first half of each part, see above */
    private var isFree = true
    private var freeSeconds = 0f
    private var target: FreeFrames? = null
    private val clock = GpuClock { target?.gpu?.add(it) }
    private var warmStop = 0
    private var settledFrames = 0
    private var warmSeconds = 0f
    private var lastFrame = 0L
    private var isRunning = true

    init {
        // The frame rate, which only the usual way of rendering keeps out of sight
        for (actor in stage.actors) actor.isVisible = false
        val cancel = "Cancel".toTextButton()
        cancel.onClick { leave() }
        panel.background = skinStrings.getUiBackground("General/Popup/InnerTable", tintColor = skinStrings.skinConfig.baseColor)
        panel.pad(10f)
        panel.add(status).padRight(15f)
        panel.add(cancel)
        stage.addActor(panel)
        Gdx.graphics.isContinuousRendering = true
        FramePacing.isMeasuring = true
        startPart(0)
    }

    //region Measuring

    private fun startPart(index: Int) {
        part = index
        isWarmingUp = true
        isFree = true
        freeSeconds = 0f
        warmStop = 0
        settledFrames = 0
        warmSeconds = 0f
        val current = parts[index]
        // Starts over after an interruption
        parts[index] = BenchmarkMeasurement(current.quality, current.view)
        game.settings.map3dQuality = current.quality
        if (current.view == BenchmarkView.Wonder) map3d?.startCloseUp(worldScreen.selectedGameView.getTile(world.capital), BenchmarkWorld.WONDER)
        moveCamera(current.view, 0f)
        status.setText("Measuring [${current.quality}]: [${current.view.label}] ([${index + 1}] of [${parts.size}])".tr())
        panel.pack()
        panel.setPosition(stage.width / 2, stage.height - 10f, Align.top)
    }

    private fun moveCamera(view: BenchmarkView, progress: Float) {
        val map3d = map3d ?: return
        mapHolder.zoom(when (view) {
            BenchmarkView.Close, BenchmarkView.Fight -> CLOSE_ZOOM
            BenchmarkView.Far -> FAR_ZOOM
            else -> 1f
        })
        fun placeOf(column: Int, row: Int): Vector2 = map3d.mapPosition(worldScreen.selectedGameView.getTile(world.tile(column, row))).cpy()
        val place = when (view) {
            BenchmarkView.Pan -> placeOf(-5, 0).lerp(placeOf(8, 1), progress)
            BenchmarkView.Fight -> placeOf(2, -2)
            BenchmarkView.Far -> placeOf(3, 0)
            else -> placeOf(1, 0)
        }
        mapHolder.scrollTo(place.x, mapHolder.maxY - place.y, true)
    }

    private fun keepFighting(map3d: Map3DView) {
        if (map3d.isFightShown) return
        val view = worldScreen.selectedGameView
        map3d.prepareFight(
            view.getForeignMapUnitView(world.attacker), view.getTile(world.attacker.getTile()),
            view.getForeignMapUnitView(world.defender), view.getTile(world.defender.getTile())
        )
        val outcome = Fight3D.Outcome(20, 30, attackerDies = false, defenderDies = false, isRanged = false, advances = false, isGunpowder = false)
        map3d.showFight(outcome)
    }

    override fun render(delta: Float) {
        if (!isRunning) {
            worldScreen.render(delta)
            return drawOverlay()
        }
        if (stageIndex >= 0) return measureStage(delta)
        // It has given up, perhaps in a quality that asks for too much
        val map3d = map3d?.takeIf { it === mapHolder.map3d } ?: return showWhatWorked()
        val current = parts[part]
        if (!isWarmingUp && current.view == BenchmarkView.Pan) moveCamera(current.view, min(1f, if (isFree) freeSeconds / FREE_SECONDS else current.seconds / SECONDS))
        if (current.view == BenchmarkView.Fight && !isIdling) keepFighting(map3d)

        if (isIdling) {
            idleFrames++
            worldScreen.render(delta)
            return drawOverlay()
        }
        if (!isWarmingUp && isFree) {
            freeSeconds += drawFree(current.free, delta)
            if (freeSeconds >= FREE_SECONDS && current.free.intervals.count >= MIN_FRAMES || freeSeconds >= MAX_SECONDS) {
                isFree = false
                target = null
                clock.drop()
                lastFrame = System.nanoTime()
            }
            return
        }
        // What the overlay has left to do does not count
        Gdx.gl.glFinish()
        val start = System.nanoTime()
        worldScreen.render(delta)
        val handedOver = System.nanoTime()
        Gdx.gl.glFinish()
        val end = System.nanoTime()
        for (popup in worldScreen.popups.toList()) popup.close()

        val interval = (end - lastFrame) / 1e6f
        lastFrame = end
        if (isWarmingUp) warmUp(map3d, current.view, delta)
        else {
            current.add((end - start) / 1e6f, interval, map3d.stats.drawCalls, map3d.stats.triangles, (handedOver - start) / 1e6f)
            if (current.seconds >= SECONDS && current.frames >= MIN_FRAMES || current.seconds >= MAX_SECONDS) finishPart(map3d, current)
        }
        drawOverlay()
    }

    private var freeStart = 0L

    /** A frame as in a game. @return how long the one before was on the screen, in seconds */
    private fun drawFree(frames: FreeFrames, delta: Float): Float {
        val start = System.nanoTime()
        // The first one comes from somewhere else
        val interval = if (target === frames) (start - freeStart) / 1e6f else 0f
        target = frames
        freeStart = start
        if (interval > 0f) frames.intervals.add(interval)
        clock.begin()
        worldScreen.render(delta)
        for (popup in worldScreen.popups.toList()) popup.close()
        drawOverlay()
        clock.end()
        val wait = DrawStages.windowWaitNanos / 1e6f
        frames.waits.add(wait)
        frames.processor.add((System.nanoTime() - start) / 1e6f - wait)
        return interval / 1000f
    }

    //endregion
    //region What it costs

    private val stages = ArrayList<StageMeasurement>()
    private var stageIndex = -1
    private var stageFrames = 0
    private var stageSeconds = 0f

    private fun startStages(map3d: Map3DView) {
        for (quality in listOf(Map3DQuality.Balanced, Map3DQuality.Full)) if (parts.any { it.quality == quality }) {
            stages.add(StageMeasurement(quality, "all of it, once", emptyList(), 1))
            stages.add(StageMeasurement(quality, "all of it", emptyList(), REPEATS))
            for (left in DrawStages.Stage.entries) stages.add(StageMeasurement(quality, left.label, listOf(left), REPEATS))
            // Another number than at the start means that the phone has grown warm meanwhile, or that something disturbed it
            stages.add(StageMeasurement(quality, "all of it again", emptyList(), REPEATS))
        }
        if (stages.isEmpty()) return startIdling(map3d, isAmbient = true)
        moveCamera(BenchmarkView.Default, 0f)
        nextStage(map3d)
    }

    private val hidden = ArrayList<Actor>()

    private fun nextStage(map3d: Map3DView) {
        for (actor in hidden) actor.isVisible = true
        hidden.clear()
        target = null
        clock.drop()
        stageFrames = 0
        stageSeconds = 0f
        if (++stageIndex == stages.size) {
            stageIndex = -1
            DrawStages.reset()
            map3d.freeSpareBuffer()
            return startIdling(map3d, isAmbient = true)
        }
        val next = stages[stageIndex]
        game.settings.map3dQuality = next.quality
        DrawStages.use(next.stages, next.repeats)
        if (DrawStages.Stage.Interface in next.stages) {
            worldScreen.stage.actors.filterTo(hidden) { it !== mapHolder && it.isVisible }
            for (actor in hidden) actor.isVisible = false
        }
        status.setText("${next.quality}: ${next.label} (${stageIndex + 1} / ${stages.size})")
        panel.pack()
        panel.setPosition(stage.width / 2, stage.height - 10f, Align.top)
    }

    private fun measureStage(delta: Float) {
        val map3d = map3d?.takeIf { it === mapHolder.map3d }
        if (map3d == null) { // A quality or a buffer too much. What was measured before is still good.
            stages.subList(stageIndex, stages.size).clear()
            stageIndex = -1
            DrawStages.reset()
            return showResults()
        }
        // Another quality or size makes new shaders and buffers first
        if (stageFrames < SETTLED_FRAMES || !map3d.isBuilt) {
            if (map3d.isBuilt) stageFrames++
            worldScreen.render(delta)
            return drawOverlay()
        }
        val frames = stages[stageIndex].frames
        stageSeconds += drawFree(frames, delta)
        if (stageSeconds >= STAGE_SECONDS && frames.intervals.count >= STAGE_FRAMES || stageSeconds >= MAX_SECONDS) nextStage(map3d)
    }

    //endregion

    private fun warmUp(map3d: Map3DView, view: BenchmarkView, delta: Float) {
        warmSeconds += min(delta, 0.05f)
        settledFrames = if (map3d.isBuilt) settledFrames + 1 else 0
        if (settledFrames < SETTLED_FRAMES) return
        val stops = if (view == BenchmarkView.Pan) PAN_STOPS else 0
        if (warmStop < stops) {
            warmStop++
            settledFrames = 0
            // Ends where the measurement starts
            moveCamera(view, 1f - warmStop.toFloat() / stops)
        }
        else if (view != BenchmarkView.Wonder || warmSeconds >= CLOSE_UP_ARRIVAL_SECONDS) isWarmingUp = false
    }

    private fun finishPart(map3d: Map3DView, current: BenchmarkMeasurement) {
        memoryBytes[current.quality] = map3d.memoryBytes
        current.parts = map3d.stats.describe()
        when (current.view) {
            BenchmarkView.Wonder -> map3d.endCloseUp()
            BenchmarkView.Fight -> map3d.cancelFight()
            else -> {}
        }
        if (part + 1 < parts.size) startPart(part + 1) else startStages(map3d)
    }

    //endregion
    //region Battery

    private val idle = ArrayList<String>()
    private var isIdling = false
    private var idleFrames = 0
    private var endOfIdling: Timer.Task? = null

    /** Counts how often the screen is drawn when nobody touches it, each frame costing power */
    private fun startIdling(map3d: Map3DView, isAmbient: Boolean) {
        isIdling = true
        idleFrames = 0
        // Here it is of interest
        FramePacing.isMeasuring = false
        game.settings.map3dAmbientFps = if (isAmbient) AMBIENT_FPS else 0
        moveCamera(BenchmarkView.Default, 0f)
        map3d.noteActivity()
        Gdx.graphics.isContinuousRendering = false
        // The first one, from which the others follow by themselves
        Gdx.graphics.requestRendering()
        status.setText("Counting frames while nothing happens".tr())
        panel.pack()
        endOfIdling = Timer.schedule(object : Timer.Task() {
            override fun run() {
                if (!isRunning) return
                idle.add("$idleFrames frames drawn in ${IDLE_SECONDS.roundToInt()} idle seconds with waves and trees ${if (isAmbient) "moving" else "at rest"}")
                if (isAmbient) startIdling(map3d, isAmbient = false) else showResults()
            }
        }, IDLE_SECONDS)
    }

    /** The world screen takes the input whenever it updates itself */
    private fun drawOverlay() {
        if (Gdx.input.inputProcessor !== stage) Gdx.input.inputProcessor = stage
        stage.act()
        stage.viewport.apply()
        stage.draw()
    }

    /** What happened in the background says nothing about the map */
    override fun resume() {
        if (isRunning && !isIdling && stageIndex < 0) startPart(part)
    }

    override fun resize(width: Int, height: Int) {
        // Turning the device would replace the world screen in the middle of it
        if (isRunning && (width != screenWidth || height != screenHeight)) leave()
        super.resize(width, height)
    }

    override fun dispose() {
        endMeasuring()
        clock.dispose()
        before.restoreSettings()
        super.dispose()
    }

    //endregion

    private fun endMeasuring() {
        FramePacing.isMeasuring = false
        DrawStages.reset()
    }

    private fun leave() {
        isRunning = false
        endMeasuring()
        endOfIdling?.cancel()
        panel.isVisible = false
        before.goBack()
    }

    private var failure: String? = null

    private fun showWhatWorked() {
        val failed = parts[part].quality
        parts.removeAll { it.quality.let { quality -> BenchmarkResults.ORDER.indexOf(quality) >= BenchmarkResults.ORDER.indexOf(failed) } }
        failure = "$failed failed: ${Map3DView.lastFailure?.take(600)}"
        if (parts.isNotEmpty()) return showResults()
        isRunning = false
        panel.isVisible = false
        Popup(this).apply {
            addGoodSizedLabel("The 3D map does not work on this device.").row()
            addGoodSizedLabel(failure!!, 13).row()
            addButton("Copy results") { Gdx.app.clipboard.contents = (listOf(failure!!) + describeDevice()).joinToString("\n") }
            addButton("Close") { leave() }
        }.open(true)
    }

    private fun showResults() {
        isRunning = false
        endMeasuring()
        panel.isVisible = false
        before.restoreSettings()
        val results = BenchmarkResults(parts, memoryBytes, listOfNotNull(failure) + describeDevice(), idle, stages)
        Gdx.app.log("3D map", results.report())
        Card(results).open(true)
    }

    /** Of the many lines a desktop has to say about itself, the first */
    private fun shortDevice() = Log.getSystemInfo().trim().lines().first() + ", " + Gdx.gl.glGetString(GL20.GL_RENDERER)

    private fun describeDevice() = listOf(
            Log.getSystemInfo().trim(),
            "${Gdx.gl.glGetString(GL20.GL_RENDERER)}, ${Gdx.gl.glGetString(GL20.GL_VERSION)}, by ${Gdx.gl.glGetString(GL20.GL_VENDOR)}",
            "Screen ${Gdx.graphics.width}x${Gdx.graphics.height}, in pixels ${Gdx.graphics.backBufferWidth}x${Gdx.graphics.backBufferHeight}, game version ${UncivGame.VERSION.text}",
            "No GL extensions needed. " + DeviceNeeds.ofThisDevice().all.joinToString(". ")
        )

    private inner class Card(results: BenchmarkResults) : Popup(this@BenchmarkScreen, maxSizePercentage = 0.96f) {
        init {
            addGoodSizedLabel("3D benchmark", 24).row()
            val advice = if (results.fastEnough != null) "Recommended quality: [${results.recommended}]"
                else "No quality keeps 60 frames per second here. [${results.recommended}] comes closest."
            addGoodSizedLabel(advice, color = Color.GOLD).row()
            add(table(results)).pad(5f).row()
            addGoodSizedLabel("Frames per second as in a game, then milliseconds for processor and GPU together: usual / slowest of 20.", 13).row()
            // Not translated, which would write version numbers in another way
            add("".toLabel(fontSize = 13).apply { setText(shortDevice()); setAlignment(Align.center) }).pad(5f).row()

            addButton("Use [${results.recommended}]") {
                before.use(results.recommended)
                leave()
            }
            addButton("Copy results") {
                try {
                    Gdx.app.clipboard.contents = results.report()
                    ToastPopup("Results copied.", this@BenchmarkScreen)
                } catch (ex: Exception) {
                    Log.debug("Could not copy to clipboard", ex)
                    ToastPopup("Could not copy to clipboard!", this@BenchmarkScreen)
                }
            }
            addButton("Close") { leave() }
        }

        private fun table(results: BenchmarkResults) = Table().apply {
            defaults().pad(2f, 9f, 2f, 9f)
            add()
            for (quality in results.qualities) add(quality.name.toLabel(if (quality == results.recommended) Color.GOLD else Color.WHITE))
            row()
            addSeparator(colSpan = results.qualities.size + 1)
            for (view in BenchmarkView.entries) {
                add(view.label.toLabel()).left()
                for (quality in results.qualities) {
                    val it = results.of(quality).first { it.view == view }
                    val text = "${it.free.framesPerSecond.roundToInt()}   ${BenchmarkResults.tenths(it.median)} / ${BenchmarkResults.tenths(it.slow)}"
                    add(text.toLabel(if (it.holdsFrameRate) Color.WHITE else Color.SALMON, hideIcons = true))
                }
                row()
            }
            fun addRow(name: String, value: (Map3DQuality) -> String) {
                add(name.toLabel()).left()
                for (quality in results.qualities) add(value(quality).toLabel(hideIcons = true))
                row()
            }
            addRow("Draw calls, at most") { quality -> results.of(quality).maxOf { it.drawCalls }.toString() }
            addRow("Triangles, at most") { quality -> "${results.of(quality).maxOf { it.triangles } / 1000}k" }
            addRow("Memory for 3D, about") { quality -> "${results.megabytes(quality)} MB" }
        }
    }

    companion object {
        private const val AMBIENT_FPS = 10
        private const val IDLE_SECONDS = 10f
        private const val CLOSE_ZOOM = 2f
        private const val FAR_ZOOM = 0.5f
        /** As in a game, and then one after the other */
        private const val FREE_SECONDS = 2.5f
        private const val SECONDS = 1.5f
        private const val STAGE_SECONDS = 0.8f
        private const val STAGE_FRAMES = 20
        /** Enough to keep the quickest phone of 2025 busy at 120 frames a second */
        private const val REPEATS = 4
        /** On slow devices, time for enough frames */
        private const val MAX_SECONDS = 6f
        private const val MIN_FRAMES = 30
        private const val SETTLED_FRAMES = 8
        private const val PAN_STOPS = 4
        private const val CLOSE_UP_ARRIVAL_SECONDS = 1.3f

        /** Leaves the current game, and returns to it when done */
        fun start(game: UncivGame) {
            val before = Before(game)
            val gameInfo: GameInfo? = before.gameInfo
            game.files.autosaves.neverSaved.add(BenchmarkWorld.GAME_ID)
            // Should anything go wrong
            if (gameInfo != null) game.files.autosaves.requestAutoSave(gameInfo)
            Concurrency.run("Benchmark") {
                try {
                    val world = BenchmarkWorld()
                    before.changeSettings()
                    val worldScreen = game.loadGame(world.game)
                    launchOnGLThread { game.pushScreen { BenchmarkScreen(world, worldScreen, before) } }
                } catch (ex: Exception) {
                    Log.error("Benchmark failed", ex)
                    launchOnGLThread { before.goBack() }
                }
            }
        }
    }
}
