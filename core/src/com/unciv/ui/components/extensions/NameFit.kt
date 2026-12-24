package com.unciv.ui.components.extensions

import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.fonts.Fonts
import yairm210.purity.annotations.Pure
import kotlin.math.max
import kotlin.math.min

/** How a name gets into a space: [scale] of its normal size, on one line or wrapped onto two */
class NameFit(val scale: Float, val isWrapped: Boolean) {
    companion object {
        /** Below this a single line is harder to read than two */
        private const val smallestLine = 0.85f
        private const val twoLines = 0.75f

        /** All widths at normal size, except [space] which is what there is */
        @Pure
        fun of(width: Float, longestWord: Float, space: Float): NameFit = when {
            width <= space -> NameFit(1f, false)
            width * smallestLine <= space -> NameFit(space / width, false)
            // Words are not broken, and two lines have to take it all, with some slack for where the break falls
            else -> NameFit(minOf(twoLines, space / max(longestWord, 1f), min(1.7f * space / width, 1f)), true)
        }
    }
}

/**
 *  Shows the whole name within [space]: smaller first, on two lines where that is not enough. Never cut.
 *  The label's cell has to be [space] wide.
 */
fun Label.fitName(space: Float) {
    // The font's own scale is what "normal size" means here
    val normal = style.font.data.scaleX
    val name = text.toString()
    wrap = false
    setEllipsis(false)
    setFontScale(normal)
    val width = prefWidth
    val longestWord = name.split(' ').maxOf { setText(it); prefWidth }
    setText(name)
    val fit = NameFit.of(width, longestWord, space)
    setFontScale(normal * fit.scale)
    wrap = fit.isWrapped
    setAlignment(Align.center)
}

/**
 *  Wraps a button's label between words only: where a word is wider than [space], the text gets smaller,
 *  down to [smallestSize], and past that the label is one line ending in an ellipsis.
 *  The label's cell has to be [space] wide.
 */
fun Label.wrapByWords(space: Float, smallestSize: Int = 13) {
    val name = text.toString()
    val normal = fontScaleX
    wrap = false
    val longestWord = name.split(' ', '\n').maxOf { setText(it); prefWidth }
    setText(name)
    if (longestWord <= space) {
        wrap = true
        return
    }
    val floor = min(smallestSize / Fonts.ORIGINAL_FONT_SIZE, normal)
    val wanted = normal * (space - 1f) / longestWord
    setFontScale(max(wanted, floor))
    if (wanted >= floor) wrap = true else setEllipsis(true)
}
