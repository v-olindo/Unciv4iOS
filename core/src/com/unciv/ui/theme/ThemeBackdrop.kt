package com.unciv.ui.theme

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.graphics.glutils.HdpiUtils
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.utils.viewport.Viewport
import com.unciv.UncivGame
import com.unciv.ui.screens.basescreen.BaseScreen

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

    private val batch by lazy { SpriteBatch(1).apply { disableBlending() } }

    fun draw() {
        val texture = ThemeTextures.getTiled(getPath()) ?: return
        val width = Gdx.graphics.width.toFloat()
        val height = Gdx.graphics.height.toFloat()
        if (width <= 0f || height <= 0f) return
        val repeats = tilesPerHeight / minOf(width, height)
        HdpiUtils.glViewport(0, 0, Gdx.graphics.width, Gdx.graphics.height)
        batch.projectionMatrix.setToOrtho2D(0f, 0f, width, height)
        batch.begin()
        batch.draw(texture, 0f, 0f, width, height, 0f, height * repeats, width * repeats, 0f)
        batch.end()
    }

    /** `null` on the first screens, which come before the skin */
    private fun getPath() = if (UncivGame.isCurrentInitialized() && BaseScreen.hasSkin()) BaseScreen.skinStrings.skinConfig.backdrop else null
}

/** For drawing beyond the safe area that a [viewport] may be limited to */
class WholeWindow(private val viewport: Viewport) {
    private val camera get() = viewport.camera
    private val unitsPerPixel = camera.viewportWidth / viewport.screenWidth.coerceAtLeast(1)

    /** The window in stage coordinates */
    val bounds = Rectangle(
        camera.position.x - camera.viewportWidth / 2 - viewport.screenX * unitsPerPixel,
        camera.position.y - camera.viewportHeight / 2 - viewport.screenY * unitsPerPixel,
        Gdx.graphics.width * unitsPerPixel,
        Gdx.graphics.height * unitsPerPixel
    )
    val projection: Matrix4 = Matrix4().setToOrtho2D(bounds.x, bounds.y, bounds.width, bounds.height)

    /** Runs [action] with nothing cut off. The batch in use must be flushed or ended. */
    inline fun draw(action: () -> Unit) {
        HdpiUtils.glViewport(0, 0, Gdx.graphics.width, Gdx.graphics.height)
        action()
        restore()
    }

    fun restore() = HdpiUtils.glViewport(viewport.screenX, viewport.screenY, viewport.screenWidth, viewport.screenHeight)
}
