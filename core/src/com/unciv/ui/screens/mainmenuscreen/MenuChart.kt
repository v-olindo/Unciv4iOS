package com.unciv.ui.screens.mainmenuscreen

import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.TemporalAction
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.theme.PaperVeil
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.ThemeTextures
import kotlin.math.PI
import kotlin.math.atan2
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.random.Random

/**
 *  Main menu backdrop: a sheet of paper over the whole window, with the map behind it showing through as an island that is
 *  in full color at its heart, a drawing further out, and ends in a ragged edge. A compass rose lies beside it.
 */
internal class MenuChart : Actor(), Disposable {
    private companion object {
        const val maskSize = 96
        const val revealTime = 1.6f
        const val compassSize = 230f
        /** Relative to the mask, which needs room to fade to nothing */
        const val islandSize = 0.66f
    }

    private val mask: Texture by lazy { createMask() }
    private var maskWasCreated = false

    private var centerX = 0f
    private var centerY = 0f
    private var mapWidth = 0f
    private var mapHeight = 0f
    private var revealed = 0f
    var compassX = 0f
    var compassY = 0f

    /** Everything outside of this is blank paper */
    val mapBounds get() = Rectangle(centerX - mapWidth / 2, centerY - mapHeight / 2, mapWidth, mapHeight)

    init {
        touchable = Touchable.disabled
    }

    /** Where the map shows: the center and size of the island */
    fun placeMap(centerX: Float, centerY: Float, width: Float, height: Float) {
        this.centerX = centerX
        this.centerY = centerY
        mapWidth = width / islandSize
        mapHeight = height / islandSize
    }

    /** Lets the map grow out of the blank sheet */
    fun reveal() {
        addAction(object : TemporalAction(revealTime, Interpolation.pow3Out) {
            override fun update(percent: Float) { revealed = percent }
        })
    }

    /** An irregular island. Red: known, green: in color, see [PaperVeil]. */
    private fun createMask(): Texture {
        maskWasCreated = true
        val random = Random(System.nanoTime())
        val phases = FloatArray(8) { random.nextFloat() * 2 * PI.toFloat() }
        val pixmap = Pixmap(maskSize, maskSize, Pixmap.Format.RGBA8888)
        val pixels = pixmap.pixels
        for (row in 0 until maskSize) for (column in 0 until maskSize) {
            val x = (column + 0.5f) / maskSize * 2 - 1
            val y = (row + 0.5f) / maskSize * 2 - 1
            val angle = atan2(y, x)
            var coast = islandSize
            for ((i, phase) in phases.withIndex()) coast += 0.050f / (1 + i * 0.35f) * sin(angle * (i + 2) + phase)
            val depth = coast - hypot(x, y)
            val offset = (row * maskSize + column) * 4
            // 0.62 is where the paper ends, see the shader
            pixels.put(offset, ((0.62f + depth * 1.9f).coerceIn(0f, 1f) * 255).toInt().toByte())
            pixels.put(offset + 1, ((0.46f + (depth - 0.19f) * 2.4f).coerceIn(0f, 1f) * 255).toInt().toByte())
            pixels.put(offset + 3, -1)
        }
        val texture = Texture(pixmap)
        texture.setFilter(Texture.TextureFilter.Linear, Texture.TextureFilter.Linear)
        pixmap.dispose()
        return texture
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        val scale = 0.02f + 0.98f * revealed
        val width = mapWidth * scale
        val height = mapHeight * scale
        PaperVeil.drawOverWindow(batch, parentAlpha, stage.viewport, mask, centerX - width / 2, centerY - height / 2, width, height)

        val compass = ThemeTextures.get("Theme/Compass.png") ?: return
        val ink = ThemeStyles.textColorOn("MainMenuScreen/Version")
        batch.setColor(ink.r, ink.g, ink.b, 0.62f * parentAlpha)
        batch.draw(compass, compassX - compassSize / 2, compassY - compassSize / 2, compassSize, compassSize)
        batch.setColor(1f, 1f, 1f, 1f)
    }

    override fun dispose() {
        if (maskWasCreated) mask.dispose()
    }
}
