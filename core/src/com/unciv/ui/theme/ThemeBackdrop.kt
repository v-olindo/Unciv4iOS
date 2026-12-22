package com.unciv.ui.theme

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.graphics.glutils.HdpiUtils
import com.unciv.UncivGame
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.SafeAreaViewport

/** Loads and keeps the skin's large textures. They are shared by all screens and live as long as the app. */
object ThemeTextures {
    private val textures = HashMap<String, Texture?>()

    /** A texture that repeats in both directions, or `null` if there is no such file */
    fun getTiled(path: String?): Texture? = load(path) {
        it.setWrap(Texture.TextureWrap.Repeat, Texture.TextureWrap.Repeat)
    }

    /** @return `null` if there is no such file, so that callers can do without */
    fun get(path: String?): Texture? = load(path) {}

    private fun load(path: String?, configure: (Texture) -> Unit): Texture? {
        if (path == null) return null
        return textures.getOrPut(path) {
            findFile(path)?.let { file ->
                Texture(file, true).also {
                    it.setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
                    configure(it)
                }
            }
        }
    }

    /** Mods with a skin can bring their own */
    private fun findFile(path: String): FileHandle? =
        UncivGame.Current.settings.visualMods.asSequence()
            .map { UncivGame.Current.files.getModFolder(it).child(path) }
            .plus(Gdx.files.internal(path))
            .firstOrNull { it.exists() }
}

/** Draws the skin's backdrop over the whole window, so the areas around the notch and home bar are part of the picture. */
object ThemeBackdrop {
    /** Repeats of the texture over the height of the window */
    private const val tilesPerHeight = 1.6f

    /** Same as the "General/Popup/Background" of the skin */
    private const val dimming = 0.45f

    private var repeats = 0f
    private val batch by lazy { SpriteBatch(1).apply { disableBlending() } }

    /** Popups darken the [stage area][viewport] only, so [isDimmed] does the same around it */
    fun draw(viewport: SafeAreaViewport, isDimmed: Boolean) {
        val texture = ThemeTextures.getTiled(getPath()) ?: return
        val width = Gdx.graphics.width.toFloat()
        val height = Gdx.graphics.height.toFloat()
        if (width <= 0f || height <= 0f) return
        repeats = tilesPerHeight / minOf(width, height)
        HdpiUtils.glViewport(0, 0, Gdx.graphics.width, Gdx.graphics.height)
        batch.projectionMatrix.setToOrtho2D(0f, 0f, width, height)
        batch.begin()
        if (isDimmed) {
            batch.setColor(dimming, dimming, dimming, 1f)
            drawPart(texture, 0f, 0f, width, height)
            batch.setColor(1f, 1f, 1f, 1f)
            drawPart(texture, viewport.screenX.toFloat(), viewport.screenY.toFloat(), viewport.screenWidth.toFloat(), viewport.screenHeight.toFloat())
        } else drawPart(texture, 0f, 0f, width, height)
        batch.end()
    }

    private fun drawPart(texture: Texture, x: Float, y: Float, width: Float, height: Float) =
        batch.draw(texture, x, y, width, height, x * repeats, (y + height) * repeats, (x + width) * repeats, y * repeats)

    /** `null` on the first screens, which come before the skin */
    private fun getPath() = if (UncivGame.isCurrentInitialized() && BaseScreen.hasSkin()) BaseScreen.skinStrings.skinConfig.backdrop else null
}
