package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.graphics.glutils.FrameBuffer
import com.badlogic.gdx.utils.Disposable
import com.unciv.models.ruleset.nation.Nation
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.PortraitNation
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow

/**
 *  The flags of all nations in the game side by side: the emblem from the nation's icon in its inner colour, on a field of its outer colour, as on the plates of its cities.
 *  Drawn once, from the same images, so nations of mods have theirs, too. Ships, companies and generals carry them, see `flag` in tools/models3d/figure.py.
 */
class FlagTexture : Disposable {
    private val cells = HashMap<String, FloatArray>()
    private var buffer: FrameBuffer? = null

    /** To be called before anything is drawn into another buffer. Does nothing unless there are nations it does not know yet. */
    fun prepare(nations: List<Nation>) {
        if (buffer != null && nations.all { it.name in cells }) return
        val layout = FlagSheet(nations.size)
        val target = FrameBuffer(Pixmap.Format.RGBA8888, FlagSheet.WIDTH, layout.height, false)
        val batch = SpriteBatch(nations.size * 6 + 10)
        try {
            batch.projectionMatrix.setToOrtho2D(0f, 0f, FlagSheet.WIDTH.toFloat(), layout.height.toFloat())
            target.begin()
            Gdx.gl.glClearColor(0f, 0f, 0f, 1f)
            Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT)
            batch.begin()
            for ((i, nation) in nations.withIndex()) draw(batch, nation, layout.x(i).toFloat(), layout.y(i).toFloat())
            batch.end()
            target.end()
        } finally {
            batch.dispose()
        }
        target.colorBufferTexture.bind(UNIT)
        Gdx.gl.glGenerateMipmap(GL20.GL_TEXTURE_2D)
        target.colorBufferTexture.setFilter(TextureFilter.MipMapLinearLinear, TextureFilter.Linear)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        cells.clear()
        for ((i, nation) in nations.withIndex()) cells[nation.name] = layout.cell(i)
        buffer?.dispose()
        buffer = target
    }

    private fun draw(batch: SpriteBatch, nation: Nation, x: Float, y: Float) {
        val (outer, inner) = FlagColors.of(nation.getOuterColor(), nation.getInnerColor())
        val white = ImageGetter.getWhiteDotDrawable().region
        fun field(color: Color, left: Float, bottom: Float, width: Float, height: Float) {
            batch.color = color
            batch.draw(white, x + left, y + bottom, width, height)
        }
        // Over its edges, so that nothing of the neighbours shows from afar. A border as on the plates: dark cloth would be lost on dark water.
        field(inner, -FlagSheet.GAP / 2f, -FlagSheet.GAP / 2f, FlagSheet.CELL_WIDTH + FlagSheet.GAP.toFloat(), FlagSheet.CELL_HEIGHT + FlagSheet.GAP.toFloat())
        field(outer, BORDER, BORDER, FlagSheet.CELL_WIDTH - 2 * BORDER, FlagSheet.CELL_HEIGHT - 2 * BORDER)
        // Without an icon it is a plain disc, which would fill the flag
        val hasIcon = nation.isCityState || ImageGetter.imageExists("NationIcons/${nation.name}") || ImageGetter.imageExists("NationPortraits/${nation.name}")
        val size = if (hasIcon) EMBLEM else DISC
        val emblem = PortraitNation(nation.name, size).image
        // A picture of its own colours, from a mod, stays as it is
        val isPlain = emblem.color == nation.getInnerColor()
        batch.color = if (isPlain) inner else emblem.color
        // Thicker than the icon, or its thin lines would fade into the field from afar
        for (i in if (isPlain) 0..8 else 4..4)
            emblem.drawable?.draw(batch, x + (FlagSheet.CELL_WIDTH - size) / 2 + (i % 3 - 1) * THICKER, y + (FlagSheet.CELL_HEIGHT - size) / 2 + (i / 3 - 1) * THICKER, size, size)
        batch.color = Color.WHITE
    }

    /** x, y of the upper corner at the pole and the way to the opposite one, in texture coordinates */
    fun cellOf(nation: String): FloatArray = cells[nation] ?: NOWHERE

    fun bind() {
        val texture = buffer?.colorBufferTexture ?: return
        texture.bind(UNIT)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
    }

    override fun dispose() {
        buffer?.dispose()
        buffer = null
        cells.clear()
    }

    companion object {
        /** The ground has it before the units do, and binds it again in the next frame */
        const val UNIT = 7
        /** How high a flag is, compared to its length */
        const val SHAPE = 0.64f
        /** How much larger flags are from afar than close up, and always in a [Crowd] */
        const val MOST = 1.4f
        /** The same whichever way they are drawn, where one takes over from the other */
        fun sizeAt(zoom: Float) = 1f + (MOST - 1f) * ((3.2f - zoom) / 1.4f).coerceIn(0f, 1f)
        private const val BORDER = 4f
        private const val EMBLEM = 52f
        private const val DISC = 28f
        private const val THICKER = 1.4f
        private val NOWHERE = floatArrayOf(0f, 0f, 0f, 0f)
    }
}

/** The colours of a nation, further apart where its emblem would be hard to tell from its field on a small flag */
object FlagColors {
    /** As in the rules for legible text: 1 for the same, 21 for black on white */
    const val LEAST_CONTRAST = 4.5f

    fun of(outer: Color, inner: Color): Pair<Color, Color> {
        val field = Color(outer.r, outer.g, outer.b, 1f)
        val emblem = Color(inner.r, inner.g, inner.b, 1f)
        val isLight = brightness(emblem) >= brightness(field)
        if (isLight) lighten(field, emblem)
        // The emblem gives way first, and the field only when it is as light or dark as can be
        part(emblem, field, if (isLight) Color.WHITE else Color.BLACK)
        part(field, emblem, if (isLight) Color.BLACK else Color.WHITE)
        return field to emblem
    }

    /** On a small flag in the open, navy, maroon and dark green all look black. The hue stays; black itself takes on a little of the emblem's. */
    private fun lighten(field: Color, emblem: Color) {
        if (max(field.r, max(field.g, field.b)) < 0.12f) field.lerp(emblem, 0.16f).add(0.04f, 0.04f, 0.04f, 0f)
        var steps = 0
        while (brightness(field) < LEAST_BRIGHTNESS && steps++ < 40) {
            // Brighter as it is, then paler where a channel is at its end
            if (max(field.r, max(field.g, field.b)) < 0.80f) field.mul(1.06f, 1.06f, 1.06f, 1f) else field.lerp(Color.WHITE, 0.03f)
        }
    }

    private fun part(color: Color, from: Color, towards: Color) {
        var steps = 0
        while (contrast(color, from) < LEAST_CONTRAST && steps++ < 40) color.lerp(towards, 0.06f)
    }

    private const val LEAST_BRIGHTNESS = 0.075f

    fun contrast(a: Color, b: Color): Float {
        val first = brightness(a) + 0.05f
        val second = brightness(b) + 0.05f
        return max(first, second) / min(first, second)
    }

    private fun brightness(color: Color) = 0.2126f * linear(color.r) + 0.7152f * linear(color.g) + 0.0722f * linear(color.b)
    private fun linear(value: Float) = if (value <= 0.04045f) value / 12.92f else ((value + 0.055f) / 1.055f).pow(2.4f)
}

/** Where each of [count] flags lies on the texture */
class FlagSheet(count: Int) {
    private val rows = max(1, (count + COLUMNS - 1) / COLUMNS)
    val height: Int
    init {
        var size = 128
        while (size < rows * (CELL_HEIGHT + GAP)) size *= 2
        height = size
    }

    fun x(i: Int) = i % COLUMNS * (CELL_WIDTH + GAP) + GAP / 2
    fun y(i: Int) = i / COLUMNS * (CELL_HEIGHT + GAP) + GAP / 2

    /** Frame buffers have their first row at the bottom, so down is towards 0 */
    fun cell(i: Int) = floatArrayOf(x(i) / WIDTH.toFloat(), (y(i) + CELL_HEIGHT) / height.toFloat(), CELL_WIDTH / WIDTH.toFloat(), -CELL_HEIGHT / height.toFloat())

    companion object {
        const val WIDTH = 1024
        const val CELL_WIDTH = 94
        const val CELL_HEIGHT = 62
        /** Between two of them, half to each */
        const val GAP = 8
        const val COLUMNS = WIDTH / (CELL_WIDTH + GAP)
    }
}
