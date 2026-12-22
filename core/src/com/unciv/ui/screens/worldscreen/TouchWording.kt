package com.unciv.ui.screens.worldscreen

import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.ui.screens.civilopediascreen.FormattedLine

/** Tutorial tasks are written for a mouse; on touch devices we say "tap" instead of "click" */
object TouchWording {
    private val click = Regex("\\bclick\\b", RegexOption.IGNORE_CASE)

    /** Where swapping one word isn't enough: on touch devices "Next unit" no longer skips units */
    private val rewritten = mapOf(
        "Cycle through units with 'Next unit' → Click 'Next turn'."
            to "Give each unit an order or tap 'Skip' → Tap 'Next turn'."
    )

    /** The "tap" version of [text], or [text] itself if it doesn't mention clicking */
    fun toTapText(text: String) =
        rewritten[text] ?: click.replace(text) { if (it.value[0] == 'C') "Tap" else "tap" }

    /**
     * Returns [lines] reworded for touch. A line keeps its original text - and with it its existing translation -
     * when the current language has no translation for the reworded one yet.
     */
    fun reword(lines: List<FormattedLine>): List<FormattedLine> {
        val language = UncivGame.Current.settings.language
        fun isTranslated(text: String) = language == Constants.english
            || UncivGame.Current.translations.get(text, language)?.get(language) != null

        return lines.map {
            val tapText = toTapText(it.text)
            if (tapText == it.text || !isTranslated(tapText)) it
            else FormattedLine(tapText, it.link, it.icon, it.extraImage, it.imageSize, it.size, it.header,
                it.indent, it.padding, it.color, it.separator, it.starred, it.centered, it.iconCrossed)
        }
    }
}
