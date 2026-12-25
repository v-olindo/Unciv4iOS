package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.files.PlatformSaverLoader
import com.unciv.logic.files.UncivFiles
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.unciv.utils.Concurrency
import com.unciv.utils.Display
import com.unciv.utils.Log
import kotlin.math.roundToInt

/** What [BenchmarkRun] has found, what is worst first. For the owner and developers, so not translated. */
class BenchmarkResultsScreen(private val report: BenchmarkReport, private val file: FileHandle) : BaseScreen(), RecreateOnResize {
    private val isWide = stage.width > stage.height

    init {
        val content = Table()
        content.top().pad(10f)
        content.defaults().left().growX()
        addScenes(content)
        val scroll = AutoScrollPane(content)
        scroll.setScrollingDisabled(true, false)

        val table = Table()
        table.setFillParent(true)
        table.add(header()).growX().row()
        table.addSeparator()
        table.add(scroll).grow().row()
        table.addSeparator()
        table.add(buttons()).growX().pad(8f)
        stage.addActor(table)
        stage.scrollFocus = scroll
    }

    private fun text(text: String, color: Color = Color.WHITE, size: Int = NORMAL, wraps: Boolean = true): Label =
        "".toLabel(color, size, hideIcons = true).apply { setText(text); wrap = wraps }

    private fun colorOf(verdict: Verdict) = when (verdict) {
        Verdict.PASS -> Color.valueOf("7fd18b")
        Verdict.WARN -> Color.valueOf("f2c14e")
        Verdict.FAIL -> Color.valueOf("ff7a6b")
    }

    private fun header() = Table().apply {
        pad(8f, 12f, 8f, 12f)
        add(text(report.verdict.name, colorOf(report.verdict), 26, wraps = false)).padRight(14f)
        val scenes = report.scenes
        val counts = Verdict.entries.reversed().map { verdict -> verdict to scenes.count { it.verdict(report.isPhone) == verdict } }.filter { it.second > 0 }
        val summary = when {
            report.failure != null -> "Not finished: ${report.failure}"
            else -> "${scenes.size} scenes: " + counts.joinToString { "${it.second} ${it.first.name}" }
        }
        val about = listOfNotNull(report.head["qualities"], report.device["model"], report.device["pixels"], report.head["commit"]?.take(9), "${(report.seconds / 60).roundToInt()} min")
        add(Table().apply {
            defaults().left().growX()
            add(text(summary, size = NORMAL)).row()
            add(text(about.joinToString(", "), Color.LIGHT_GRAY, SMALL))
        }).growX()
    }

    private fun addScenes(content: Table) {
        if (!report.isPhone) content.add(text("The budgets are for phones, so nothing is judged on this screen.", Color.LIGHT_GRAY)).row()
        val scenes = report.scenes.sortedWith(
            compareByDescending<SceneResult> { it.verdict(report.isPhone) }.thenByDescending { it.judged(report.isPhone).firstOrNull()?.share ?: 0.0 })
        for (scene in scenes) {
            content.add(row(scene)).padBottom(4f).row()
            content.addSeparator(Color(1f, 1f, 1f, 0.15f))
        }
        content.add(text("Times are shown but not judged until they have been calibrated on the iPhone 16 Pro. File: ${file.name()}", Color.LIGHT_GRAY, SMALL)).padTop(6f)
    }

    private fun row(scene: SceneResult) = Table().apply {
        val verdict = scene.verdict(report.isPhone)
        val title = Table().apply {
            defaults().left()
            add(text(verdict.name, colorOf(verdict), NORMAL, wraps = false)).width(64f)
            add(text(scene.label + (if (report.scenes.any { it.quality != scene.quality }) ", ${scene.quality}" else ""), size = NORMAL)).growX()
        }
        val lines = Table().apply {
            defaults().left().growX()
            scene.error?.let { add(text(it.take(500), colorOf(Verdict.FAIL), SMALL)).row() }
            for (warning in scene.warnings) add(text(warning, colorOf(Verdict.WARN), SMALL)).row()
            // The three closest to their limit say how good it is
            val worst = scene.judged(report.isPhone).filter { it.budget.fail > 0 || it.verdict != Verdict.PASS }.take(3)
            if (worst.isNotEmpty()) add(Table().apply {
                defaults().left()
                for (it in worst) add(text("${short(it.value)} ${if (it.budget.fail > 0) "of ${short(it.budget.fail)} " else ""}${it.metric.label}", colorOf(it.verdict), SMALL, wraps = false)).padRight(12f).also { cell -> if (!isWide) cell.row() }
                add().growX()
            }).row()
            for ((name, frames) in scene.frames)
                add(text("$name: usual frame ${frames.workAt(0.5f).roundToInt()} ms, 1 in 20 over ${frames.workAt(0.95f).roundToInt()}, longest ${frames.max.roundToInt()}; " +
                    "${frames.over(BenchmarkReport.OVER_30_FPS)} of ${frames.count} over 33 ms, ${frames.over(50f)} over 50", Color.LIGHT_GRAY, SMALL)).row()
            if (scene.times.isNotEmpty())
                add(text(scene.times.entries.filter { !it.key.endsWith(" first") && " closed " !in it.key }.joinToString { "${it.key} ${it.value.roundToInt()} ms" }, Color.LIGHT_GRAY, SMALL)).row()
        }
        if (isWide) {
            add(title).top().width(this@BenchmarkResultsScreen.stage.width * 0.33f)
            add(lines).growX().top()
        } else {
            add(title).growX().row()
            add(lines).growX().padLeft(64f)
        }
    }

    private fun short(value: Double) = if (value >= 10000) "${(value / 1000).roundToInt()}k" else BenchmarkReport.number(value).toString()

    private fun buttons() = Table().apply {
        defaults().pad(4f).minHeight(44f).growX().uniformX()
        add("Copy".toTextButton().onClick {
            val isCopied = try { Gdx.app.clipboard.contents = report.toJson(); true } catch (ex: Exception) {
                Log.debug("Could not copy to clipboard", ex)
                false
            }
            ToastPopup(if (isCopied) "Results copied." else "Could not copy to clipboard!", this@BenchmarkResultsScreen)
        })
        add("Save file".toTextButton().onClick(::saveFile))
        val close = "Close".toTextButton()
        close.onActivation {
            // The run may have turned the screen, and the results are shown as it was
            if (Display.hasOrientation()) Display.setOrientation(game.settings.displayOrientation)
            game.popScreen()
        }
        close.keyShortcuts.add(KeyCharAndCode.BACK)
        add(close)
    }

    /** With the file chooser of the system, on iOS to anywhere the Files app can reach */
    private fun saveFile() = UncivFiles.saverLoader.saveGame(report.toJson(), false, file.name(),
        { tell("Saved.") }, { if (it !is PlatformSaverLoader.Cancelled) Log.error("Could not save the results", it); tell("Could not save the file!") })

    private fun tell(text: String) = Concurrency.runOnGLThread { ToastPopup(text, this@BenchmarkResultsScreen) }

    override fun recreate(): BaseScreen = BenchmarkResultsScreen(report, file)

    private companion object {
        // At the usual size of the interface on a phone, about 13 and 11 points
        const val NORMAL = 20
        const val SMALL = 17
    }
}
