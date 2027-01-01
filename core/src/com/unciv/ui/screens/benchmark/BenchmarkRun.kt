package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.LifecycleListener
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.profiling.GLErrorListener
import com.badlogic.gdx.graphics.profiling.GLInterceptor
import com.badlogic.gdx.graphics.profiling.GLProfiler
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.viewport.ScreenViewport
import com.unciv.UncivGame
import com.unciv.json.json
import com.unciv.models.metadata.GameSettings
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.logic.GameInfo
import com.unciv.ui.audio.MusicMood
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.onClick
import com.unciv.ui.crashhandling.CrashScreen
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.moments.MomentSetting
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DView
import com.unciv.utils.Concurrency
import com.unciv.utils.DebugUtils
import com.unciv.utils.Display
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DrawStages
import com.unciv.utils.Log
import com.unciv.utils.MemoryCare
import com.unciv.utils.launchOnGLThread
import java.lang.ref.WeakReference
import java.text.SimpleDateFormat
import java.util.Date
import java.util.EnumSet
import java.util.Locale

/**
 *  Plays fixed scenes in the real game without anybody touching it, and writes down what they cost. The same code on desktop, simulator and phone.
 *  See docs/ios-port/Benchmark.md; the scenes are in [BenchmarkScenes].
 *
 *  While it runs, [UncivGame.render] hands each frame to [frame]. The scenes are a coroutine that goes on by one step before each frame, so they
 *  read from top to bottom, whatever screens come and go meanwhile.
 *
 *  The game's settings are replaced by [settings], which are never saved: also a run that is killed leaves nothing behind.
 */
class BenchmarkRun private constructor(private val game: UncivGame, val options: BenchmarkOptions) {
    private val playersSettings = game.settings
    private val settings = createSettings()
    val qualities = options.qualities.ifEmpty { listOf(playersSettings.map3dQuality) }
    private val graphics = FixedStepGraphics(Gdx.graphics)
    private val wasMapAlive = DebugUtils.KEEP_MAP_ALIVE
    private val wasMapVisible = DebugUtils.VISIBLE_MAP
    private val profiler = GLProfiler(graphics.real)
    private val started = System.nanoTime()
    private val width = Gdx.graphics.width
    private val height = Gdx.graphics.height

    lateinit var report: BenchmarkReport
        private set
    private val file = (BenchmarkProbe.ask { folder() } ?: game.files.getLocalFile("Benchmarks")).child("benchmark-${SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())}.json")
    private lateinit var script: Iterator<Unit>
    private val overlay = Stage(ScreenViewport())
    private val status = "".toLabel()
    private val panel = Table()
    private var isCancelled = false
    private var wasInterrupted = false

    private val lifecycle = object : LifecycleListener {
        override fun pause() { wasInterrupted = true }
        override fun resume() {}
        override fun dispose() {}
    }

    /** What is not about the device is as in a new installation, so that results can be compared */
    private fun createSettings() = GameSettings().apply {
        val old = json().fromJson(GameSettings::class.java, json().toJson(playersSettings))
        isTemporary = true
        screenSize = old.screenSize
        displayOrientation = old.displayOrientation
        iosUseDisplayCutout = old.iosUseDisplayCutout
        screenMode = old.screenMode
        windowState = old.windowState
        multiplayer = old.multiplayer
        fontFamilyData = old.fontFamilyData
        version = old.version
        map3d = true
        map3dQuality = old.map3dQuality
        showTutorials = false
        rewardMoments = MomentSetting.Off
        // The world screen would find one here and make a toast of it
        tutorialTasksCompleted.add("Create a trade route")
        autoUnitCycle = false
        soundEffectsVolume = 0f
        citySoundsVolume = 0f
        musicVolume = 0f
        voicesVolume = 0f
        haptics = false
        // As far out as a player can go
        maxWorldZoomOut = 4f
    }

    //region Frames

    /** What the last frame has drawn, while [isCounting] */
    class Counts(val drawCalls: Int, val triangles: Int, val shaderSwitches: Int, val textureBindings: Int, val glCalls: Int)
    var counts = Counts(0, 0, 0, 0, 0)
        private set
    /** Milliseconds from the start of the last frame until the GPU was done with it */
    var lastWork = 0f
        private set
    var glErrors = 0
        private set
    private var lastEnd = 0L

    /** Takes the time of each frame while there is one. Nothing is counted then, as that takes time itself. */
    var recorder: FrameTimes? = null
        set(value) {
            field = value
            graphics.step = if ((value != null || isCounting) && !isNatural) options.stepMillis / 1000f else null
        }
    /** Every game there was, by scene. Weak, to see which of them are still in memory once they should be gone. */
    private val games = ArrayList<Pair<String, WeakReference<GameInfo>>>()
    internal fun noteGame(name: String, gameInfo: GameInfo) { games.add("$name (${round})" to WeakReference(gameInfo)) }
    internal fun gamesAlive() = games.filter { it.second.get() != null }.map { it.first }

    /** Given the game of the next turn once all have played, before it is shown. On the thread that has worked it out. */
    @Volatile var afterTurn: ((GameInfo) -> Unit)? = null

    var isCounting = false
        set(value) {
            // The profiler asks after every call. Errors from before are those of frames that were not counted.
            if (value && !field) takeErrors()
            field = value
            if (value) profiler.enable() else profiler.disable()
            graphics.step = if (value || recorder != null) options.stepMillis / 1000f else null
        }

    /** GL keeps an error until somebody asks, but no more than one of each kind. So this only finds that there were some, not how many. */
    private fun takeErrors() {
        for (i in 0 until 10) {
            val error = Gdx.gl.glGetError()
            if (error == GL20.GL_NO_ERROR) return
            countError(error)
        }
    }

    private fun countError(error: Int) {
        glErrors++
        if (glErrors <= 20) Gdx.app.error("Benchmark", "GL error ${GLInterceptor.resolveErrorNumber(error)} at ${scene?.id ?: "the start of the game"}")
    }

    internal fun frame(render: () -> Unit) {
        if (isCancelled) return stop("Cancelled")
        if (game.screen is CrashScreen) return stop("The game has crashed, see lasterror.txt")
        if (Gdx.graphics.width != width || Gdx.graphics.height != height) return stop("The size of the screen has changed")
        try {
            if (script.hasNext()) script.next() else return stop(null)
        } catch (ex: Throwable) {
            Log.error("Benchmark failed", ex)
            return stop("$ex at ${ex.stackTrace.firstOrNull()}")
        }
        if (!Gdx.graphics.isContinuousRendering) Gdx.graphics.isContinuousRendering = true
        if (isCounting) profiler.reset()
        if (isFree) return drawFree(render)
        // What the last one has left to do does not count
        Gdx.gl.glFinish()
        val start = System.nanoTime()
        val allocated = if (recorder == null) null else BenchmarkProbe.ask { allocatedBytes() }
        render()
        val garbage = if (allocated == null) -1f else ((BenchmarkProbe.ask { allocatedBytes() } ?: allocated) - allocated) / 1024f
        val handedOver = System.nanoTime()
        Gdx.gl.glFinish()
        val end = System.nanoTime()
        lastWork = (end - start) / 1e6f
        recorder?.add(lastWork, if (lastEnd == 0L) lastWork else (end - lastEnd) / 1e6f, (handedOver - start) / 1e6f, garbage)
        lastEnd = end
        if (isCounting) counts = Counts(profiler.drawCalls, (profiler.vertexCount.total / 3).toInt(), profiler.shaderSwitches, profiler.textureBindings, profiler.calls)
        if (frameNumber++ % FRAMES_BETWEEN_LOOKS == 0) lookAtMemory()
        drawOverlay()
    }

    /** As in a game, where processor and GPU do not wait for each other: then [recorder] gets how fast it is, and what the processor and the GPU have done for it */
    var isFree = false
        set(value) {
            field = value
            freeStart = 0L
            if (!value) gpuClock?.drop()
        }
    /** In real time and at the pace of the game, which rests when a player would */
    var isNatural = false
    private var freeStart = 0L
    private var gpuClock: GpuClock? = null

    private fun drawFree(render: () -> Unit) {
        val clock = gpuClock ?: GpuClock { recorder?.addGpu(it) }.also { gpuClock = it }
        val start = System.nanoTime()
        clock.begin()
        render()
        clock.end()
        val processor = (System.nanoTime() - start - DrawStages.windowWaitNanos) / 1e6f
        // The first one comes from something else
        if (freeStart != 0L) recorder?.add(processor, (start - freeStart) / 1e6f, processor)
        freeStart = start
        lastEnd = System.nanoTime()
        drawOverlay()
    }

    private var frameNumber = 0
    private var peakFootprint = 0L
    /** What Java had taken from the system at that moment. With garbage, as nothing is collected for it: at the end of a scene, after collecting, it is less. */
    private var heapTakenAtPeak = 0L

    private fun lookAtMemory() {
        val footprint = BenchmarkProbe.ask { footprintBytes() } ?: return
        if (footprint <= peakFootprint) return
        peakFootprint = footprint
        heapTakenAtPeak = Runtime.getRuntime().totalMemory()
    }

    /** Takes all touches, so that nobody plays along */
    private fun drawOverlay() {
        if (Gdx.input.inputProcessor !== overlay) Gdx.input.inputProcessor = overlay
        // The scenes are over the moment the settings of the player are back
        overlay.act(0.03f)
        overlay.viewport.update(width, height, true)
        overlay.draw()
    }

    //endregion
    //region Scenes

    private var scene: SceneResult? = null
    internal var round = 1

    internal fun begin(id: String, label: String, quality: Map3DQuality): SceneResult {
        val result = SceneResult(id, label, quality, round)
        scene = result
        report.running = "$id $quality"
        settings.map3dQuality = quality
        glErrors = 0
        peakFootprint = 0L
        wasInterrupted = false
        describeState(result, "Start")
        status.setText("Benchmark: $label, $quality")
        panel.pack()
        panel.setPosition(overlay.width / 2 - panel.width * panel.scaleX / 2, overlay.height * 0.75f)
        Gdx.app.log("Benchmark", "$id $quality")
        save()
        return result
    }

    internal fun end(result: SceneResult) {
        recorder = null
        isCounting = false
        takeErrors()
        result.atMost(Metric.GlErrors, glErrors.toDouble(), "")
        lookAtMemory()
        if (peakFootprint > 0) {
            result.facts["footprintPeakMB"] = megabytes(peakFootprint).toString()
            result.facts["heapTakenAtPeakMB"] = megabytes(heapTakenAtPeak).toString()
            result.facts["outsideJavaAtPeakMB"] = megabytes(peakFootprint - heapTakenAtPeak).toString()
        }
        val memory = describeMemory()
        result.atMost(Metric.HeapMegabytes, memory.getValue("heapMB").toDouble(), "")
        result.facts.putAll(memory)
        describeState(result, "End")
        if (wasInterrupted) result.warnings.add("The game was in the background meanwhile")
        // The map has given up; the rest of the run would measure the flat one
        if (result.error == null) Map3DView.lastFailure?.let { if (it != oldFailure) result.error = "The 3D map has failed: ${it.take(1500)}" }
        oldFailure = Map3DView.lastFailure
        report.scenes.add(result)
        report.running = null
        save()
    }
    /** All we can tell about where memory goes, see "Where the memory goes" in docs/ios-port/Benchmark.md */
    private fun describeMemory(): Map<String, String> {
        val runtime = Runtime.getRuntime()
        val facts = linkedMapOf<String, Number>()
        facts["heapWithGarbageMB"] = megabytes(runtime.totalMemory() - runtime.freeMemory())
        val state = MemoryState.now()
        facts["heapMB"] = megabytes(state.heapBytes)
        facts["heapTakenMB"] = megabytes(state.heapTakenBytes)
        // RoboVM has none and names a number beyond all sense
        if (runtime.maxMemory() < 1L shl 38) facts["heapLimitMB"] = megabytes(runtime.maxMemory())
        facts["nativeBuffersMB"] = megabytes(state.nativeBytes)
        facts["liveMeshes"] = state.meshes
        facts["liveShaders"] = state.shaders
        facts["liveFramebuffers"] = state.framebuffers
        facts["threads"] = Thread.activeCount()
        BenchmarkProbe.ask { collector() }?.let(facts::putAll)
        if (MemoryCare.collections > 0) {
            facts["collectionsAskedFor"] = MemoryCare.collections
            facts["longestCollectionMillis"] = BenchmarkReport.tenths(MemoryCare.longestMillis)
        }
        GpuMemory.current?.let {
            facts["gpuTexturesMB"] = megabytes(it.textureBytes)
            facts["gpuTextures"] = it.textureCount
            facts["gpuMeshesMB"] = megabytes(it.meshBytes)
            facts["gpuDepthMB"] = megabytes(it.renderbufferBytes)
        }
        return facts.mapValues { it.value.toString() }
    }

    private var oldFailure = Map3DView.lastFailure

    private fun describeState(result: SceneResult, at: String) {
        BenchmarkProbe.ask { thermalState() }?.let {
            result.facts["thermal$at"] = it
            if (it == "Serious" || it == "Critical") result.warnings.add("The device was hot, which slows it down: $it at the ${at.lowercase()}")
        }
        BenchmarkProbe.ask { batteryPercent() }?.let { result.facts["battery$at"] = it.toString() }
        BenchmarkProbe.ask { batteryState() }?.let { result.facts["power$at"] = it }
        BenchmarkProbe.ask { footprintBytes() }?.let { result.facts["footprintMB$at"] = megabytes(it).toString() }
        BenchmarkProbe.ask { availableBytes() }?.let { result.facts["availableMB$at"] = megabytes(it).toString() }
    }

    //endregion
    //region Report

    private fun describeBuild() = linkedMapOf(
        "date" to SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(Date()),
        "version" to UncivGame.VERSION.toSerializeString(),
        "commit" to (BenchmarkProbe.current.commit ?: "unknown"),
        "built" to (BenchmarkProbe.current.buildDate ?: "unknown"),
        "qualities" to qualities.joinToString(" "),
        "orientation" to (if (width > height) "landscape" else "portrait"),
        "framesPerPath" to options.frames.toString(),
        "stepMillis" to options.stepMillis.toString()
    )

    private fun describeDevice(): Map<String, String> {
        val insets = Display.getSafeInsets()
        return linkedMapOf(
            "platform" to Gdx.app.type.name,
            "system" to Log.getSystemInfo().trim().lines().joinToString("; ") { it.trim() }.take(400),
            "renderer" to "${Gdx.gl.glGetString(GL20.GL_RENDERER)}, ${Gdx.gl.glGetString(GL20.GL_VERSION)}",
            "points" to "${width}x$height",
            "pixels" to "${Gdx.graphics.backBufferWidth}x${Gdx.graphics.backBufferHeight}",
            "safeInsets" to "${insets.left},${insets.top},${insets.right},${insets.bottom}",
            "phoneSized" to Display.isPhoneSized().toString(),
            "lowPowerMode" to Display.isLowPowerMode().toString(),
            "screenSize" to settings.screenSize.name,
            "extendedToFullscreen" to Display.isEdgeToEdgeEnabled().toString(),
            "glErrorsBefore" to glErrors.toString(),
            "interfaceTexturesMB" to megabytes(ImageGetter.textures().sumOf { it.bytes() }).toString()
        ).apply {
            for ((name, value) in describeMemory()) put("$name at start", value)
            BenchmarkProbe.ask { footprintBytes() }?.let { put("footprintMB at start", megabytes(it).toString()) }
            BenchmarkProbe.ask { device() }?.let { putAll(it) }
        }
    }

    private fun Texture.bytes() = width * height * 4L * (if (minFilter.isMipMap) 4 else 3) / 3

    internal fun save() {
        report.seconds = (System.nanoTime() - started) / 1e9f
        try {
            file.parent().mkdirs()
            file.writeString(report.toJson(), false, Charsets.UTF_8.name())
            val old = file.parent().list().filter { it.name().startsWith("benchmark-") && it.extension() == "json" }.sortedByDescending { it.name() }
            for (tooOld in old.drop(KEPT_FILES)) tooOld.delete()
        } catch (ex: Exception) {
            Log.error("Could not write the results of the benchmark", ex)
        }
    }

    /** @param failure Why it did not get to the end */
    private fun stop(failure: String?) {
        report.failure = failure
        report.isFinished = failure == null
        if (failure == null) report.running = null
        save()
        restore()
        current = null
        Gdx.app.log("Benchmark", "finished: ${report.verdict} ${failure ?: ""} ${file.file().absolutePath}")
        // The crash screen has more to say
        if (game.screen !is CrashScreen) {
            // What it kept of the scenes is not needed any more
            Map3DView.releaseScene()
            Concurrency.runOnGLThread {
                game.forgetGame()
                val screen = { BenchmarkResultsScreen(report, file) }
                game.pushScreen { screen() }
                if (exits) exitSoon()
            }
        } else {
            restoreOrientation()
            if (exits) Gdx.app.exit()
        }
        Concurrency.runOnGLThread { overlay.dispose() }
    }

    /** The game as it was before. Also after a start that went wrong halfway. */
    private fun restore() {
        // The profiler has put itself in place of the GL functions
        isCounting = false
        recorder = null
        profiler.disable()
        Gdx.graphics = graphics.real
        Gdx.app.removeLifecycleListener(lifecycle)
        DebugUtils.KEEP_MAP_ALIVE = wasMapAlive
        DebugUtils.VISIBLE_MAP = wasMapVisible
        Map3DView.guard.isSuspended = false
        game.settings = playersSettings
        Gdx.graphics.isContinuousRendering = playersSettings.isContinuousRenderingNow
        game.musicController.setVolume(playersSettings.musicVolume)
        game.musicController.chooseTrack(suffixes = listOf(MusicMood.Menu, MusicMood.Ambient), flags = EnumSet.of(MusicTrackChooserFlags.SuffixMustMatch))
    }

    private fun restoreOrientation() {
        if (options.orientation != null) Display.setOrientation(playersSettings.displayOrientation)
    }

    /** Once the results have been on the screen, for a picture of them */
    private fun exitSoon() = com.badlogic.gdx.utils.Timer.schedule(object : com.badlogic.gdx.utils.Timer.Task() {
        override fun run() = Gdx.app.exit()
    }, if (options.shot == null) 0.5f else 8f)

    //endregion

    /** Apps do not end themselves on iOS */
    private val exits = options.exits && Gdx.app.type == Application.ApplicationType.Desktop

    /** From here on everything is as the benchmark needs it, until [restore] */
    private fun prepare() {
        Gdx.graphics = graphics
        profiler.listener = GLErrorListener(::countError)
        takeErrors()
        game.settings = settings
        // It tries what may well be too much. That must not count against 3D in the player's own game.
        Map3DView.guard.isSuspended = true
        DebugUtils.KEEP_MAP_ALIVE = true
        game.musicController.setVolume(0f)
        Gdx.app.addLifecycleListener(lifecycle)
        report = BenchmarkReport(describeBuild(), describeDevice(), Display.isPhoneSized())
        script = BenchmarkScenes(this, game).script()

        val cancel = "Cancel".toTextButton()
        cancel.onClick { isCancelled = true }
        panel.background = BaseScreen.skinStrings.getUiBackground("General/Popup/InnerTable", tintColor = BaseScreen.skinStrings.skinConfig.baseColor)
        panel.pad(10f)
        panel.add(status).padRight(15f)
        panel.add(cancel)
        overlay.addActor(panel)
        // Fits a phone's points as well as the pixels of a screenshot
        panel.isTransform = true
        panel.setScale(minOf(width, height) / 560f)
        save()
    }

    companion object {
        /** Games with this id are never saved */
        const val GAME_ID = "3d3d3d3d-0000-4000-8000-000000000002"
        private const val KEPT_FILES = 10
        private const val FRAMES_BETWEEN_LOOKS = 5

        var current: BenchmarkRun? = null
            private set

        internal fun megabytes(bytes: Long) = BenchmarkReport.tenths(bytes / 1048576f)

        /** Leaves the current game, which is saved first */
        fun start(game: UncivGame, options: BenchmarkOptions) {
            if (current != null) return
            game.files.autosaves.neverSaved.add(GAME_ID)
            val players = game.gameInfo
            Concurrency.run("Start benchmark") {
                if (players != null) game.files.autosaves.requestAutoSave(players).join()
                launchOnGLThread {
                    if (options.orientation != null && Display.hasOrientation()) {
                        Display.setOrientation(options.orientation)
                        // The system turns the screen when it likes
                        com.badlogic.gdx.utils.Timer.schedule(object : com.badlogic.gdx.utils.Timer.Task() {
                            override fun run() { begin(game, options) }
                        }, 2f)
                    } else begin(game, options)
                }
            }
        }

        private fun begin(game: UncivGame, options: BenchmarkOptions) {
            if (current != null) return
            var run: BenchmarkRun? = null
            try {
                run = BenchmarkRun(game, options)
                run.prepare()
                current = run
            } catch (ex: Throwable) {
                // The game goes on as if nobody had asked
                Gdx.app.error("Benchmark", "finished: FAIL, it did not start", ex)
                run?.restore()
                run?.restoreOrientation()
                game.screen?.let { ToastPopup("The benchmark could not be started.", it) }
            }
            Gdx.graphics.requestRendering()
        }

        /** By the way the game was launched, or by a file the player has put there. To be asked once, when the game is ready. */
        fun startIfRequested(game: UncivGame) {
            val request = BenchmarkProbe.ask { launchRequest() } ?: BenchmarkProbe.ask {
                val order = folder().child(BenchmarkProbe.START_FILE)
                // Gone before it begins: a run that crashes must not start with every start
                if (order.exists()) order.readString().also { order.delete() } else null
            } ?: return
            start(game, BenchmarkOptions.parse(request))
        }
    }
}
