package com.unciv.ui.components.fonts

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.BitmapFont
import com.badlogic.gdx.graphics.g2d.BitmapFontCache
import com.badlogic.gdx.graphics.g2d.GlyphLayout

/**
 *  A font some of whose characters are pictures with colours of their own, like the coins of [Fonts.gold].
 *
 *  A label lays its colour over all it draws. With dark text on paper that would leave a black shape, and with red text a red flask. So these characters
 *  only take the transparency of the text. Which ones they are is in [NativeBitmapFontData.painted].
 */
class PaintedBitmapFont(data: NativeBitmapFontData) : BitmapFont(data, data.regions, false) {
    override fun newFontCache(): BitmapFontCache = Cache(this)

    private class Cache(font: BitmapFont) : BitmapFontCache(font, font.usesIntegerPositions()) {
        private var glyphsOnPage = IntArray(0)

        override fun setText(layout: GlyphLayout, x: Float, y: Float) {
            super.setText(layout, x, y)
            unpaint(1f)
        }

        override fun addText(layout: GlyphLayout, x: Float, y: Float) {
            super.addText(layout, x, y)
            unpaint(1f)
        }

        override fun tint(tint: Color) {
            super.tint(tint)
            unpaint(tint.a)
        }

        /** The vertices are in the order of the glyphs, for each page of the font on its own */
        private fun unpaint(alpha: Float) {
            val painted = (font.data as NativeBitmapFontData).painted
            if (painted.size == 0 || !hasAny(painted)) return
            if (glyphsOnPage.size < pageCount) glyphsOnPage = IntArray(pageCount)
            glyphsOnPage.fill(0)
            val color = Color.toFloatBits(1f, 1f, 1f, alpha)
            for (l in 0 until layouts.size) {
                val runs = layouts[l].runs
                for (r in 0 until runs.size) {
                    val glyphs = runs[r].glyphs
                    for (g in 0 until glyphs.size) {
                        val glyph = glyphs[g]
                        val first = glyphsOnPage[glyph.page]++ * FLOATS_PER_GLYPH
                        if (!painted.contains(glyph.id)) continue
                        val vertices = getVertices(glyph.page)
                        for (corner in 0 until 4) vertices[first + corner * FLOATS_PER_CORNER + 2] = color
                    }
                }
            }
        }

        private fun hasAny(painted: com.badlogic.gdx.utils.IntSet): Boolean {
            for (l in 0 until layouts.size) {
                val runs = layouts[l].runs
                for (r in 0 until runs.size) {
                    val glyphs = runs[r].glyphs
                    for (g in 0 until glyphs.size) if (painted.contains(glyphs[g].id)) return true
                }
            }
            return false
        }
    }

    private companion object {
        /** x, y, colour, u, v */
        const val FLOATS_PER_CORNER = 5
        const val FLOATS_PER_GLYPH = 4 * FLOATS_PER_CORNER
    }
}
