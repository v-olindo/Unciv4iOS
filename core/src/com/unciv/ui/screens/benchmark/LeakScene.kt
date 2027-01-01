package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.graphics.glutils.FrameBuffer
import com.badlogic.gdx.utils.Disposable
import com.unciv.UncivGame
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.LoadingScreen
import com.unciv.ui.screens.basescreen.UncivStage
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.ui.screens.overviewscreen.EmpireOverviewScreen
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeScreen
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DShaders

/**
 *  Does one thing at a time again and again, undoes it each time, and writes down how much more memory there is in use afterwards. What does not go back to
 *  about nothing is where memory is lost, be it by us, libGDX, the driver of the GPU or Java's collector: the last two cannot be seen from the inside.
 *
 *  Only runs when asked for, with `scenes=leaks`. It has no budget.
 */
internal class LeakScene(private val scenes: BenchmarkScenes, private val run: BenchmarkRun, private val game: UncivGame) {
    suspend fun Steps.play(quality: Map3DQuality) {
        val result = run.begin(ID, "One thing at a time", quality)
        scenes.run { toMenu() }

        // How much it varies by itself
        again(result, "nothing", 10) {}
        againAndDispose(result, "texture of 1024 x 1024", 20) {
            val pixmap = Pixmap(1024, 1024, Pixmap.Format.RGBA8888)
            pixmap.setColor(1f, 0f, 0f, 1f)
            pixmap.fill()
            Texture(pixmap, true).also { pixmap.dispose(); draw(it) }
        }
        againAndDispose(result, "framebuffer as large as the screen", 20) {
            FrameBuffer(Pixmap.Format.RGBA8888, Gdx.graphics.backBufferWidth, Gdx.graphics.backBufferHeight, true).apply {
                begin()
                Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT or GL20.GL_DEPTH_BUFFER_BIT)
                end()
                draw(colorBufferTexture)
            }
        }
        againAndDispose(result, "mesh of 1 MB", 20) {
            Mesh(true, 60000, 0, VertexAttribute.Position(), VertexAttribute.ColorPacked(), VertexAttribute.TexCoords(0)).apply {
                setVertices(FloatArray(60000 * 6))
                brush.shader.bind()
                render(brush.shader, GL20.GL_TRIANGLES)
            }
        }
        againAndDispose(result, "batch of a screen", 20) { batch() }
        // What was lost with each closed screen before UncivStage disposed of it
        val kept = ArrayList<Batch>()
        again(result, "batch of a screen, kept", 20) { kept.add(batch()) }
        for (batch in kept) batch.dispose()
        againAndDispose(result, "all shaders of the 3D map", 5) { Map3DShaders(quality == Map3DQuality.Economy, quality == Map3DQuality.Full, quality != Map3DQuality.Economy).also { it.compileAll() } }
        againAndDispose(result, "loading screen", 10) { LoadingScreen(game.screen).also { it.render(0.03f) }.let { screen -> Disposable { screen.dispose() } } }
        // A new font each time
        again(result, "main menu", 5) { scenes.run { toMenu() } }
        // Only Java objects
        again(result, "save read", 5) { scenes.load("late-game") }

        again(result, "early game and back to the menu", 5) { scenes.run { open(result) { load("early-game") }; toMenu() } }
        again(result, "late game and back to the menu", 4) { scenes.run { open(result) { load("late-game") }; toMenu() } }
        // As a player who loads one after the other, where the 3D map keeps what it can
        again(result, "early game, late game, menu", 3) {
            scenes.run {
                open(result, keepsScene = true) { load("early-game") }
                open(result, keepsScene = true) { load("late-game") }
                toMenu()
            }
        }
        val world = scenes.run { open(result) { load("late-game") } }
        if (world != null) scenes.run {
            val civ = world.gameInfo.getCurrentPlayerCivilization()
            val view = world.selectedGameView
            val other = civ.getKnownCivs().filter { it.isMajorCiv() && it.isAlive() }.minByOrNull { it.civID }
            again(result, "city screen", 10) { show(result, world, "city", "leaks") { CityScreen(view.getCityView(civ.getCapital()!!)) } }
            again(result, "overview", 10) { show(result, world, "overview", "leaks") { EmpireOverviewScreen(view.civView) } }
            again(result, "technologies", 10) { show(result, world, "techTree", "leaks") { TechTreeScreen.create(civ) } }
            if (other != null) again(result, "leader", 10) { show(result, world, "leader", "leaks") { DiplomacyScreen(view.civView, view.getForeignCivView(other)) } }
        }
        brush.dispose()
        run.end(result)
    }

    private val brush = SpriteBatch(10)

    /** The driver may put off all work for something that is never used */
    private fun draw(texture: Texture) {
        brush.begin()
        brush.draw(texture, 0f, 0f, 1f, 1f)
        brush.end()
    }

    private fun batch() = UncivStage.getBatch().apply {
        begin()
        ImageGetter.getWhiteDotDrawable().draw(this, 0f, 0f, 1f, 1f)
        end()
    }

    private suspend fun Steps.againAndDispose(result: SceneResult, name: String, times: Int, make: () -> Disposable) = again(result, name, times) {
        val made = make()
        yield(Unit)
        made.dispose()
    }

    private suspend fun Steps.again(result: SceneResult, name: String, times: Int, action: suspend Steps.() -> Unit) {
        // The first time loads what stays for good
        action()
        rest()
        val before = MemoryState.now().values()
        repeat(times) { action(); yield(Unit) }
        rest()
        val after = MemoryState.now().values()
        val more = before.mapNotNull { (key, value) -> after[key]?.let { key to (it - value) } }.filter { (key, value) -> value >= 0.1 || value <= -0.1 || key == "footprintMB" }
        result.facts["$name, $times times"] = more.joinToString { (key, value) -> "$key ${if (value > 0) "+" else ""}${BenchmarkReport.number(value)}" }.ifEmpty { "the same" }
        Gdx.app.log("Benchmark", "leaks: $name, $times times: ${result.facts["$name, $times times"]}")
    }

    /** What is freed by the GL thread or the system some frames later */
    private suspend fun Steps.rest() = repeat(10) { yield(Unit) }

    companion object { const val ID = "leaks" }
}
