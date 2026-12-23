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
            to "Give each unit an order or tap 'Skip' → Tap 'Next turn'.",
        "Clicking 'Next unit' moves to the next idle unit in the queue (as listed in Overview -> Units). After issuing an order to an unit, if 'Auto Unit Cycle' in Options -> Gameplay is enabled, you will automatically select the next idle unit."
            to "Tapping 'Unit needs orders' goes to the next idle unit in the queue (as listed in Overview -> Units). After issuing an order to an unit, if 'Auto Unit Cycle' in Options -> Gameplay is enabled, you will automatically select the next idle unit.",
        "If you don't want to move a unit this turn, you can skip it by clicking 'Next unit' again, or command the unit to 'Skip turn'."
            to "If you don't want to move a unit this turn, tap 'Skip'.",
        "If you want to disable the 'Next unit' feature entirely, you can toggle it in Options -> Gameplay -> Check for idle units."
            to "If you don't want to be asked for orders at all, you can turn off Options -> Gameplay -> Check for idle units.",
        "If you'd rather 'Next unit' cycle the units and not mark them as Done, you can change it in the Options -> Gameplay menu."
            to "If you'd rather cycle through the units without marking them as done, you can change it in the Options -> Gameplay menu.",
        "You can also cycle through the idle units using the left and right triangles on the Unit Table in the lower left of the screen. Or by default using the Cycle button next to the 'Next Unit' button."
            to "You can also cycle through the idle units using the left and right triangles on the unit panel in the lower left of the screen."
    )

    /** The "tap" version of [text], or [text] itself if it doesn't mention clicking */
    fun toTapText(text: String) =
        rewritten[text] ?: click.replace(text) { if (it.value[0] == 'C') "Tap" else "tap" }

    /** [text] reworded for touch, or as it is when the current language can only translate the original */
    fun reword(text: String): String {
        val tapText = toTapText(text)
        return if (tapText == text || !isTranslated(tapText)) text else tapText
    }

    private fun isTranslated(text: String): Boolean {
        val language = UncivGame.Current.settings.language
        return language == Constants.english
            || UncivGame.Current.translations.get(text, language)?.get(language) != null
    }

    /**
     * Returns [lines] reworded for touch. A line keeps its original text - and with it its existing translation -
     * when the current language has no translation for the reworded one yet.
     */
    fun reword(lines: List<FormattedLine>): List<FormattedLine> {
        return lines.map {
            val tapText = toTapText(it.text)
            if (tapText == it.text || !isTranslated(tapText)) it
            else FormattedLine(tapText, it.link, it.icon, it.extraImage, it.imageSize, it.size, it.header,
                it.indent, it.padding, it.color, it.separator, it.starred, it.centered, it.iconCrossed)
        }
    }
}
