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
        val outer = nation.getOuterColor()
        val inner = nation.getInnerColor()
        val white = ImageGetter.getWhiteDotDrawable().region
        fun field(color: Color, left: Float, bottom: Float, width: Float, height: Float) {
            batch.color = color
            batch.draw(white, x + left, y + bottom, width, height)
        }
        // Over its edges, so that nothing of the neighbours shows from afar. A border as on the plates: dark cloth would be lost on dark water.
        field(inner, -FlagSheet.GAP / 2f, -FlagSheet.GAP / 2f, FlagSheet.CELL_WIDTH + FlagSheet.GAP.toFloat(), FlagSheet.CELL_HEIGHT + FlagSheet.GAP.toFloat())
        field(outer, BORDER, BORDER, FlagSheet.CELL_WIDTH - 2 * BORDER, FlagSheet.CELL_HEIGHT - 2 * BORDER)
        val emblem = PortraitNation(nation.name, EMBLEM).image
        batch.color = emblem.color
        emblem.drawable?.draw(batch, x + (FlagSheet.CELL_WIDTH - EMBLEM) / 2, y + (FlagSheet.CELL_HEIGHT - EMBLEM) / 2, EMBLEM, EMBLEM)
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
        fun sizeAt(zoom: Float) = 1f + (MOST - 1f) * ((1.7f - zoom) / 0.7f).coerceIn(0f, 1f)
        private const val BORDER = 4f
        private const val EMBLEM = 54f
        private val NOWHERE = floatArrayOf(0f, 0f, 0f, 0f)
    }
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
